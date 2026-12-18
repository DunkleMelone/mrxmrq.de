<script lang="ts">
	import { browser } from '$app/environment';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { untrack } from 'svelte';
	import { tr } from '$lib/i18n';
	import { account, ApiError, errorText } from '$lib/account.svelte';
	import { useFooter } from '$lib/footer.svelte';
	import { getGame } from '$lib/games';
	import DailyHub from '$lib/games/DailyHub.svelte';
	import { DIFFICULTY_NAMES, fmtTime } from '$lib/games/format';
	import GameShell from '$lib/games/GameShell.svelte';
	import Leaderboard from '$lib/games/Leaderboard.svelte';
	import PlayerStats from '$lib/games/PlayerStats.svelte';
	import ResultCard from '$lib/games/ResultCard.svelte';
	import { GameRun, Saver, Ticker } from '$lib/games/run.svelte';
	import Stat from '$lib/games/Stat.svelte';
	import Board from '$lib/games/sudoku/Board.svelte';
	import Hearts from '$lib/games/sudoku/Hearts.svelte';
	import { conflicts, countOf, History, isFull, move, place, toggleNote, val, type Grid } from '$lib/games/sudoku/logic';
	import Pad from '$lib/games/sudoku/Pad.svelte';
	import { MoveLog, type Op } from '$lib/games/sudoku/replay';
	import Replays from '$lib/games/sudoku/Replays.svelte';
	import type { RunView, SudokuPuzzle } from '$lib/games/types';
	import BandDeco from '$lib/minecraft/BandDeco.svelte';
	import { reveal } from '$lib/minecraft/reveal';

	const game = getGame('sudoku')!;
	// malte: 16 × 16 with the letters A–G, free games only
	const LEVELS = ['easy', 'medium', 'hard', 'expert', 'malte'];
	const NOTHING = new Set<number>();
	const ticker = new Ticker();

	// the address says what is on the board (`?play=daily` or a level), so a reload stays there and
	// the back button leads to the choice; without it the choice is shown, unless today's puzzle is
	// going: that continues, and only `?play=choice`, the way back from a board, shows the choice then
	const wanted = $derived(browser ? page.url.searchParams.get('play') : null);
	const choice = $derived(wanted === 'daily' || LEVELS.includes(wanted ?? '') ? wanted : null);
	const mode = $derived(choice && choice !== 'daily' ? 'free' : 'daily');
	// only a click starts a clock: an address alone continues what is going, or leads to the choice
	let clicked = false;

	let run = $state(new GameRun<SudokuPuzzle>('sudoku', 'daily'));
	const continuing = $derived(!choice && wanted !== 'choice' && run.view?.run.status === 'playing');
	let saver = $derived(new Saver(run as GameRun<unknown>));

	let grid = $state<Grid>({ entries: '0'.repeat(81), notes: Array(81).fill(0) });
	let history = new History();
	// what the player does, for the replay (accounts that record replays)
	const log = new MoveLog();
	// History is plain JS; this counter makes undo/redo buttons follow it
	let steps = $state(0);
	let selected = $state<number | null>(null);
	let notesMode = $state(false);
	let wrong = $state(new Set<number>());
	let message = $state<string | null>(null);
	let loadError = $state<string | null>(null);
	let confirmGiveUp = $state(false);
	let refresh = $state(0);

	const view = $derived(run.view);
	const puzzle = $derived(view?.puzzle);
	const playing = $derived(view?.run.status === 'playing');
	const clashes = $derived(conflicts(grid.entries));
	// 9, or 16 in the Malte mode
	const n = $derived(Math.round(Math.sqrt(grid.entries.length)));
	const counts = $derived(Array.from({ length: n }, (_, k) => countOf(grid.entries, k + 1)));
	const canUndo = $derived(steps >= 0 && history.canUndo);
	const canRedo = $derived(steps >= 0 && history.canRedo);

	useFooter(() => ({
		links: [
			{ href: '#game-title', label: tr('Spiel', 'Game') },
			{ href: '#bestenlisten', label: tr('Bestenlisten', 'Leaderboards') },
			{ href: '#replays', label: 'Replays' },
			{ href: '#statistik', label: tr('Statistik', 'Statistics') }
		]
	}));

	$effect(() => ticker.start());
	$effect(() => saver.watch());

	function take(next: RunView<SudokuPuzzle>) {
		grid = { entries: next.puzzle.entries, notes: next.puzzle.notes };
		history = new History();
		steps = 0;
		wrong = new Set();
		message = null;
		confirmGiveUp = false;
		if (selected === null) selected = next.puzzle.givens.indexOf('0');
		// every Sudoku of an account that records replays (daily and free)
		if (next.run.status === 'playing' && !next.run.guest && account.user?.replays !== false) {
			log.resume(next.run.id, next.puzzle.givens, grid, now());
		} else {
			log.done();
		}
	}

	/** tenths of a second since the start of the run, on the server's clock */
	const now = () => Math.floor(run.elapsed(performance.now()) / 100);

	function record(op: Op, cell = -1, digit = 0) {
		log.add({ t: now(), op, cell, digit });
	}

	async function load(options: { new?: boolean } = {}) {
		const current = run;
		const start = clicked || options.new;
		clicked = false;
		loadError = null;
		try {
			const next = start ? await current.start(options) : await current.peek();
			if (current !== run) return;
			if (next) take(next);
			else if (choice) goto('/games/sudoku/', { replaceState: true });
			if (continuing) goto('/games/sudoku/?play=daily', { replaceState: true });
		} catch (err) {
			loadError = errorText(err);
		}
	}

	function open(next: string | null) {
		saver.flush();
		const free = !!next && next !== 'daily';
		run = new GameRun<SudokuPuzzle>('sudoku', free ? 'free' : 'daily', free ? next : null);
		selected = null;
		load();
	}

	function play(next: string) {
		clicked = true;
		if (next === choice) load();
		else goto(`/games/sudoku/?play=${next}`);
	}

	// once it is known who is playing, and again after logging in or out
	$effect(() => {
		if (!account.ready) return;
		void account.user?.name;
		const next = choice;
		untrack(() => open(next));
	});

	function change(next: Grid, op: 'p' | 'n', cell: number, digit: number) {
		record(op, cell, digit);
		history.push(grid);
		steps++;
		grid = next;
		saver.queue(next);
		if (isFull(next.entries) && conflicts(next.entries).size === 0) submit();
	}

	function enter(digit: number) {
		if (!puzzle || !playing || selected === null || puzzle.givens[selected] !== '0') return;
		const i = selected;
		message = null;
		if (wrong.has(i)) wrong = new Set([...wrong].filter((w) => w !== i));
		if (notesMode && digit) {
			if (grid.entries[i] === '0') change(toggleNote(grid, i, digit), 'n', i, digit);
			return;
		}
		// the same digit again clears the cell
		const value = grid.entries[i] === String(digit) ? 0 : digit;
		change(place(grid, i, value), 'p', i, value);
	}

	/** Clears the selected cell; the pad's button also clears the notes of an empty one. */
	function erase(filledOnly = false) {
		if (selected === null || puzzle?.givens[selected] !== '0' || (filledOnly && grid.entries[selected] === '0')) return;
		change(place(grid, selected, 0), 'p', selected, 0);
	}

	function undo() {
		const before = history.undo(grid);
		if (before) (record('u'), (grid = before), steps++, saver.queue(before));
	}

	function redo() {
		const after = history.redo(grid);
		if (after) (record('r'), (grid = after), steps++, saver.queue(after));
	}

	async function check() {
		if (!playing) return;
		try {
			// the log goes along: if this check takes the last heart, the Sudoku ends here
			record('c');
			const moves = log.text();
			const res = await run.act<RunView<SudokuPuzzle> & { wrong: number[]; heartsTaken: number }>('check', {
				entries: grid.entries,
				...(moves ? { moves } : {})
			});
			wrong = new Set(res.wrong);
			if (res.run.status !== 'playing') {
				log.done();
				refresh++;
				return;
			}
			const n = res.wrong.length;
			const taken = res.heartsTaken;
			const cells = n === 1 ? tr('Ein Feld ist falsch (rot markiert)', 'One cell is wrong (marked red)') : tr(`${n} Felder sind falsch (rot markiert)`, `${n} cells are wrong (marked red)`);
			message = !n
				? tr('Bisher alles richtig.', 'All correct so far.')
				: taken
					? `${cells}: ${taken === 1 ? tr('ein Herz weg.', 'one heart gone.') : tr(`${taken} Herzen weg.`, `${taken} hearts gone.`)}`
					: `${cells}. ${tr('Schon bekannt, kostet nichts.', 'Already known, costs nothing.')}`;
		} catch (err) {
			message = errorText(err);
		}
	}

	async function submit() {
		try {
			await saver.flush();
			const moves = log.text();
			const res = await run.act('solve', { entries: grid.entries, ...(moves ? { moves } : {}) });
			if (res.run.status !== 'playing') {
				log.done();
				refresh++;
			}
		} catch (err) {
			message = err instanceof ApiError && err.status === 422 ? tr('Noch nicht ganz richtig.', 'Not quite right yet.') : errorText(err);
		}
	}

	async function giveUp() {
		if (!confirmGiveUp) {
			confirmGiveUp = true;
			return;
		}
		try {
			const moves = log.text();
			await run.act('give-up', moves ? { moves } : {});
			log.done();
			refresh++;
		} catch (err) {
			message = errorText(err);
		}
		confirmGiveUp = false;
	}

	function onkeydown(event: KeyboardEvent) {
		if (!puzzle || !playing) return;
		const target = event.target as HTMLElement;
		if (target.closest('input, textarea, select, [contenteditable]')) return;
		const mod = event.ctrlKey || event.metaKey;
		if (mod && event.key.toLowerCase() === 'z') {
			event.preventDefault();
			return event.shiftKey ? redo() : undo();
		}
		if (mod && event.key.toLowerCase() === 'y') {
			event.preventDefault();
			return redo();
		}
		if (mod || event.altKey) return;
		if (event.key.startsWith('Arrow')) {
			event.preventDefault();
			selected = move(selected ?? 0, event.key, n);
			(document.querySelector(`[data-cell="${selected}"]`) as HTMLElement | null)?.focus();
		} else if (/^[1-9]$/.test(event.key) || (n > 9 && /^[a-g]$/i.test(event.key))) {
			// 16 × 16: the letters A–G type 10–16
			event.preventDefault();
			enter(val(event.key));
		} else if (event.key === 'Backspace' || event.key === 'Delete' || event.key === '0') {
			event.preventDefault();
			erase(true);
		} else if (event.key.toLowerCase() === 'n') {
			notesMode = !notesMode;
		}
	}
</script>

<svelte:window {onkeydown} />

<svelte:head>
	<title>Sudoku · Games · mrxmrq</title>
	<meta name="description" content={tr(
			'Jeden Tag ein Sudoku für alle und freie Sudokus von leicht bis Experte. Mit Notizen, Serien und Bestenlisten.',
			'A Sudoku for everyone every day and free Sudokus from easy to expert. With notes, streaks and leaderboards.'
		)} />
</svelte:head>

{#if !choice}
<GameShell {game} eyebrow={tr('Spiel wählen', 'Choose a game')} start>
	{#if loadError}
		<div class="box flat problem" role="alert">
			<p>{loadError}</p>
			<button class="btn small" onclick={() => load()}>{tr('Nochmal', 'Try again')}</button>
		</div>
	{:else if continuing || (!run.view && !run.waiting)}
		<div class="loading" aria-busy="true" aria-label={tr('Wird geladen', 'Loading')}><span class="skeleton"></span></div>
	{:else}
		<DailyHub
			{run}
			kind="sudoku"
			tone={game.tone}
			freeTitle={tr('Freies Sudoku', 'Free Sudoku')}
			freeText={tr('Jederzeit, so oft du willst. Zählt nicht fürs Tagesrätsel und hat eigene Bestenlisten.', 'Any time, as often as you like. Doesn’t count for the daily puzzle and has leaderboards of its own.')}
			lostText={tr('Nicht geschafft. Morgen gibt es ein neues.', 'Not solved. There’s a new one tomorrow.')}
			levels={LEVELS.map((id) => ({ id, detail: id === 'malte' ? tr('16 × 16 mit Buchstaben', '16 × 16 with letters') : undefined }))}
			onplay={play}
		>
			{#snippet board(daily)}
				<Board
					givens={daily.puzzle.givens}
					entries={daily.puzzle.entries}
					notes={daily.puzzle.notes}
					selected={null}
					conflicts={NOTHING}
					wrong={NOTHING}
					solution={daily.run.status === 'playing' ? null : daily.puzzle.solution}
					disabled
					onselect={() => {}}
				/>
			{/snippet}
		</DailyHub>
		<a class="training box flat" href="/games/sudoku/training/">
			<span>
				<strong>{tr('Training', 'Training')}</strong>
				{tr('Sudoku lernen mit Tipps, die den nächsten Schritt erklären. Ohne Herzen und ohne Bestenliste.', 'Learn Sudoku with hints that explain the next step. No hearts and no leaderboard.')}
			</span>
			<span class="go" aria-hidden="true">→</span>
		</a>
	{/if}
</GameShell>
{:else}
<GameShell {game} eyebrow={mode === 'daily' ? tr('Tägliches Rätsel', 'Daily puzzle') : tr('Freies Sudoku', 'Free Sudoku')}>
	{#snippet status()}
		{#if view && puzzle}
			<Stat label={tr('Stufe', 'Level')} value={DIFFICULTY_NAMES[puzzle.difficulty] ?? puzzle.difficulty} />
			<Stat label={tr('Zeit', 'Time')} value={fmtTime(run.elapsed(ticker.now), false)} />
			{#if puzzle.hearts}<Hearts max={puzzle.hearts.max} left={puzzle.hearts.left} />{/if}
			{#if view.streak}<Stat label={tr('Serie', 'Streak')} value={view.streak.current} tone={view.streak.current ? 'gold' : undefined} />{/if}
		{/if}
	{/snippet}

	{#snippet aside()}
		<a class="back" href="/games/sudoku/?play=choice">{tr('← Zur Auswahl', '← Back to the choice')}</a>

		{#if view && puzzle && !playing}
			<ResultCard
				reward={view.reward}
				solved={view.run.status === 'won'}
				title={view.run.status === 'won'
					? tr(`${DIFFICULTY_NAMES[puzzle.difficulty]} geschafft`, `${DIFFICULTY_NAMES[puzzle.difficulty]} done`)
					: puzzle.hearts?.left === 0
						? tr('Keine Herzen mehr', 'Out of hearts')
						: tr('Aufgegeben', 'Given up')}
				figures={[
					{ label: tr('Zeit', 'Time'), value: fmtTime(view.run.durationMs) },
					{ label: tr('Fehler', 'Mistakes'), value: String(view.run.mistakes) },
					...(puzzle.hearts ? [{ label: tr('Herzen', 'Hearts'), value: `${puzzle.hearts.left}/${puzzle.hearts.max}` }] : []),
					{ label: tr('Prüfungen', 'Checks'), value: String(view.run.hints) }
				]}
				untilNext={mode === 'daily' ? run.untilNext(ticker.now) : undefined}
			>
				{#if view.run.status !== 'won'}<p class="note">{tr('Die Lösung steht jetzt grau im Brett.', 'The solution is now shown in grey on the board.')}</p>{/if}
				{#if mode === 'free'}
					<button class="btn small" data-tone="sky" disabled={run.busy} onclick={() => load({ new: true })}>{tr('Neues Sudoku', 'New Sudoku')}</button>
				{/if}
			</ResultCard>
		{:else if puzzle}
			<Pad
				{n}
				{counts}
				{notesMode}
				{canUndo}
				{canRedo}
				disabled={!playing || run.busy}
				ondigit={enter}
				onerase={() => erase()}
				onnotes={() => (notesMode = !notesMode)}
				onundo={undo}
				onredo={redo}
			/>
			<div class="actions">
				<button class="btn small" data-tone="sky" disabled={run.busy} onclick={check}>
					{tr('Prüfen', 'Check')}{#if puzzle.hearts} <span class="cost">· {tr('kostet Herzen', 'costs hearts')}</span>{/if}
				</button>
				<button class="btn small" disabled={run.busy} onclick={giveUp}>{confirmGiveUp ? tr('Wirklich?', 'Really?') : tr('Aufgeben', 'Give up')}</button>
				{#if mode === 'free'}
					<button class="btn small" disabled={run.busy} onclick={() => load({ new: true })}>{tr('Neu', 'New')}</button>
				{/if}
			</div>
			<p class="hint soft">
				{tr(
					`Prüfen markiert falsche Felder: jedes kostet ein Herz (ein schon markiertes nicht noch einmal). Sind alle ${puzzle.hearts?.max ?? 3} Herzen weg, ist das Sudoku verloren. Die Zeit läuft ab dem Start, auch in Pausen. Tastatur: 1–9${n > 9 ? ' und A–G' : ''}, Pfeile, Entf, N für Notizen.`,
					`Check marks wrong cells: each costs a heart (one already marked not again). With all ${puzzle.hearts?.max ?? 3} hearts gone the Sudoku is lost. The time runs from the start, also during breaks. Keyboard: 1–9${n > 9 ? ' and A–G' : ''}, arrows, Delete, N for notes.`
				)}
			</p>
		{/if}
	{/snippet}

	<div class="play">
		{#if loadError}
			<div class="box flat problem" role="alert">
				<p>{loadError}</p>
				<button class="btn small" onclick={() => load()}>{tr('Nochmal', 'Try again')}</button>
			</div>
		{:else if !puzzle}
			<div class="loading" aria-busy="true" aria-label={tr('Wird geladen', 'Loading')}><span class="skeleton"></span></div>
		{:else}
			<Board
				givens={puzzle.givens}
				entries={grid.entries}
				notes={grid.notes}
				{selected}
				conflicts={clashes}
				{wrong}
				solution={playing ? null : puzzle.solution}
				disabled={!playing}
				onselect={(i) => (selected = i)}
			/>
			<p class="message" role="status">
				{#if run.offline}{tr('Keine Verbindung, es geht gleich weiter …', 'No connection, back in a moment …')}{:else if saver.failed}{tr('Nicht gespeichert, wird wiederholt …', 'Not saved, retrying …')}{:else}{message ?? ''}{/if}
			</p>
		{/if}
	</div>
</GameShell>
{/if}

<section id="bestenlisten" class="band teeth" aria-labelledby="boards-h">
	<div class="wrap">
		<div class="band-head" use:reveal>
			<div>
				<h2 id="boards-h" class="h-band">{tr('Bestenlisten', 'Leaderboards')}</h2>
				<p class="soft">{tr('Tagesrätsel und freie Sudokus getrennt, jede Stufe für sich. Nur gelöste zählen.', 'Daily puzzles and free Sudokus apart, each level on its own. Only solved ones count.')}</p>
			</div>
			<a class="btn small" href="/bestenliste/#sudoku">{tr('Alle Rekorde →', 'All records →')}</a>
		</div>
		<Leaderboard game="sudoku" tone={game.tone} {refresh} run={view?.run.guest ? view.run.id : null} />
	</div>
</section>

<section id="replays" class="band teeth" data-band="night" aria-labelledby="replays-h">
	<BandDeco stars seed={44} count={4} />
	<div class="wrap">
		<div class="band-head" use:reveal>
			<div>
				<h2 id="replays-h" class="h-band">Replays</h2>
				<p class="soft">
					{tr(
						'Fertige Sudokus Zug um Zug nachschauen, Tages-Sudokus je Tag, freie nach Stufe. Die von heute siehst du, sobald du selbst fertig bist.',
						'Watch finished Sudokus move by move, daily ones by day, free ones by level. Today’s show up once you’re done yourself.'
					)}
				</p>
			</div>
		</div>
		<Replays {refresh} />
	</div>
</section>

<section id="statistik" class="band teeth" data-tone={game.tone} aria-labelledby="stats-h">
	<BandDeco seed={72} count={5} />
	<div class="wrap">
		<div class="band-head" use:reveal>
			<div>
				<h2 id="stats-h" class="h-band">{tr('Deine Statistik', 'Your statistics')}</h2>
				<p class="soft">{tr('Tagesrätsel-Serie und deine Bestzeiten je Stufe', 'Daily streak and your best times per level')}</p>
			</div>
		</div>
		<PlayerStats game="sudoku" tone="sky" {refresh}>
			{#snippet extra(stats)}
				{#if stats.free}
					<div class="box flat levels" use:reveal>
						<h3 class="eyebrow">{tr('Freie Sudokus', 'Free Sudokus')}</h3>
						<table>
							<thead><tr><th>{tr('Stufe', 'Level')}</th><th>{tr('Gelöst', 'Solved')}</th><th>{tr('Bestzeit', 'Best time')}</th></tr></thead>
							<tbody>
								{#each LEVELS as l (l)}
									{@const s = stats.free[l]}
									<tr>
										<th scope="row">{DIFFICULTY_NAMES[l]}</th>
										<td class="num">{s.won}/{s.played}</td>
										<td class="num">{fmtTime(s.bestMs)}</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				{/if}
			{/snippet}
		</PlayerStats>
	</div>
</section>

<style>
	.play {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 10px;
	}

	.message {
		min-height: 24px;
		margin: 0;
		font-weight: 700;
		text-align: center;
	}

	.loading .skeleton {
		width: min(560px, 88vw);
		aspect-ratio: 1;
	}

	.problem {
		max-width: min(480px, 100%);
	}

	.problem p {
		margin: 0 0 8px;
		font-weight: 600;
	}

	.back {
		display: inline-block;
		margin-bottom: 14px;
		font-weight: 800;
	}

	.actions {
		display: flex;
		flex-wrap: wrap;
		gap: 0 2px;
		margin-top: 8px;
	}

	.cost {
		font-size: 0.75em;
		opacity: 0.8;
	}

	.hint {
		margin: 4px 0 0;
		font-size: 0.82rem;
		font-weight: 600;
	}

	/* short screens: the board and the pad come first */
	@media (max-height: 800px) and (min-width: 1100px) {
		.hint {
			display: none;
		}

		.back {
			margin-bottom: 8px;
		}
	}

	.training {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
		width: 100%;
		margin-top: 28px;
		color: inherit;
		font-weight: 600;
		text-decoration: none;
	}

	.training strong {
		display: block;
		font-weight: 800;
	}

	.training .go {
		font-size: 1.4rem;
		font-weight: 800;
	}

	.note {
		margin: 0 0 10px;
		font-weight: 600;
	}

	.levels {
		max-width: 520px;
		margin-top: 20px;
	}

	table {
		width: 100%;
		border-collapse: collapse;
	}

	th,
	td {
		padding: 8px 6px;
		text-align: left;
		border-top: 2px solid color-mix(in srgb, currentColor 14%, transparent);
	}

	thead th {
		border-top: 0;
		font-size: 0.75rem;
		text-transform: uppercase;
		opacity: 0.7;
	}

	td.num {
		text-align: right;
	}
</style>
