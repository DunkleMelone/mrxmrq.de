<script lang="ts">
	import { tr } from '$lib/i18n';
	import { account, api, errorText } from '$lib/account.svelte';
	import { getGame } from '$lib/games';
	import { isMuted, setMuted, sounds } from '$lib/games/chess/sounds';
	import PuzzleArena from '$lib/games/chess/PuzzleArena.svelte';
	import { PuzzlePlay, toMove, type MoveOutcome, type PuzzleView } from '$lib/games/chess/puzzle.svelte';
	import GameShell from '$lib/games/GameShell.svelte';
	import Leaderboard from '$lib/games/Leaderboard.svelte';
	import MediaToggle from '$lib/games/MediaToggle.svelte';
	import { GameRun, Ticker } from '$lib/games/run.svelte';
	import Stat from '$lib/games/Stat.svelte';
	import BandDeco from '$lib/minecraft/BandDeco.svelte';
	import { reveal } from '$lib/minecraft/reveal';

	/**
	 * Puzzle Rush: as many puzzles as possible, each a little harder. Three misses end the run;
	 * "3 Minuten" and "5 Minuten" also end when the time is up, "Survival" has no clock. The clock
	 * and the score are the server's; the browser only counts down to show it. Accounts only.
	 */
	interface RushPuzzle {
		format: 'rush';
		limitMs: number | null;
		solved: number;
		strikes: number;
		index: number;
		log: { id: string; rating: number; ok: boolean }[];
		puzzle: PuzzleView | null;
	}
	interface RushOutcome extends MoveOutcome {
		missed?: { line: string[]; san: string[] };
		next?: PuzzleView;
	}
	type RushView = Awaited<ReturnType<GameRun<RushPuzzle>['act']>> & { result?: RushOutcome | { status: 'time' | 'ended' | 'over' } };

	const MODES = [
		{ id: '3', name: ['3 Minuten', '3 minutes'], text: ['So viele wie möglich in drei Minuten.', 'As many as you can in three minutes.'] },
		{ id: '5', name: ['5 Minuten', '5 minutes'], text: ['Etwas mehr Zeit zum Nachdenken.', 'A little more time to think.'] },
		{ id: 'survival', name: ['Survival', 'Survival'], text: ['Ohne Uhr, bis zum dritten Fehler.', 'No clock, until the third miss.'] }
	] as const;
	const STRIKES = 3;

	const chess = getGame('chess')!;
	const game = { id: 'chess-rush', name: 'Puzzle Rush', tone: 'redstone', icon: chess.icon };
	const play = new PuzzlePlay();
	const ticker = new Ticker(100);
	let mode = $state<'3' | '5' | 'survival'>('3');
	let run = $state(new GameRun<RushPuzzle>('chess-rush', 'free', '3'));
	let message = $state<{ tone: 'grass' | 'redstone' | null; text: string } | null>(null);
	let best = $state<Record<string, number | null>>({});
	let refresh = $state(0);
	let muted = $state(false);
	let ending = false;
	/** replaying a missed puzzle after the run: unrated, as often as wanted */
	let replay = $state<{ ids: string[]; index: number; view: PuzzleView; moves: string[]; status: 'playing' | 'solved' | 'shown' } | null>(null);
	let replayMessage = $state<{ tone: 'grass' | 'redstone' | 'gold' | null; text: string } | null>(null);

	const view = $derived(run.view as RushView | null);
	const rush = $derived(view?.puzzle ?? null);
	const active = $derived(view?.run.status === 'playing');
	const missed = $derived(rush && !active ? rush.log.filter((e) => !e.ok) : []);
	const left = $derived.by(() => {
		if (!view || !rush?.limitMs) return null;
		const elapsed = active ? view.run.elapsedMs + Math.max(0, ticker.now - run.receivedAt) : (view.run.durationMs ?? rush.limitMs);
		return Math.max(0, rush.limitMs - elapsed);
	});

	$effect(() => {
		muted = isMuted();
	});
	$effect(() => {
		void account.user;
		if (!account.ready || !account.user) return;
		loadBest();
		resume();
	});
	$effect(() => {
		if (!active) return;
		return ticker.start();
	});
	// the time is up: the server ends the run (with the score it has)
	$effect(() => {
		if (active && left === 0 && !ending) {
			ending = true;
			run.act<RushView>('rush', { end: true }).finally(() => {
				ending = false;
				finished();
			});
		}
	});
	$effect(() => () => play.stop());

	async function loadBest() {
		try {
			const stats = await api<{ rush: Record<string, { best: number | null }> }>('games/chess-rush/stats');
			best = Object.fromEntries(Object.entries(stats.rush).map(([k, v]) => [k, v.best]));
		} catch {
			best = {};
		}
	}

	/** A run of any mode still going (another tab, a refresh) is picked up again. */
	async function resume() {
		for (const m of MODES) {
			const r = new GameRun<RushPuzzle>('chess-rush', 'free', m.id);
			try {
				const v = await r.peek();
				if (v && v.run.status === 'playing') {
					mode = m.id;
					run = r;
					if (v.puzzle.puzzle) play.load(v.puzzle.puzzle, false);
					return;
				}
			} catch {
				// nothing going in this mode
			}
		}
	}

	async function openReplay(ids: string[], index: number) {
		replayMessage = null;
		try {
			const start = await api<PuzzleView>(`chess/puzzles/replay/${ids[index]}`);
			replay = { ids, index, view: start, moves: [], status: 'playing' };
			play.load(start);
			window.scrollTo({ top: 0, behavior: 'smooth' });
		} catch (err) {
			replayMessage = { tone: 'redstone', text: errorText(err) };
		}
	}

	async function onReplayMove(uci: string) {
		const r = replay;
		if (!r || r.status !== 'playing') return;
		try {
			const res = await play.play(uci, (u) => api<MoveOutcome>(`chess/puzzles/replay/${r.ids[r.index]}/moves`, { moves: [...r.moves, u] }), true);
			if (res.status === 'wrong') {
				replayMessage = { tone: 'redstone', text: tr('Nicht ganz. Versuch es noch einmal!', 'Not quite. Try again!') };
				return;
			}
			r.moves = [...r.moves, uci];
			if (res.status === 'solved') {
				sounds.win();
				r.status = 'solved';
				replayMessage = { tone: 'grass', text: tr('Gelöst!', 'Solved!') };
			} else replayMessage = { tone: 'gold', text: tr('Richtig! Weiter.', 'Right! Keep going.') };
		} catch (err) {
			replayMessage = { tone: 'redstone', text: errorText(err) };
		}
	}

	async function showReplaySolution() {
		const r = replay;
		if (!r) return;
		try {
			const sol = await api<{ line: string[]; san: string[] }>(`chess/puzzles/replay/${r.ids[r.index]}/solution`);
			r.status = 'shown';
			replayMessage = { tone: null, text: tr('So geht die Lösung.', 'This is the solution.') };
			play.showLine(r.view, sol.line, sol.san);
		} catch (err) {
			replayMessage = { tone: 'redstone', text: errorText(err) };
		}
	}

	function closeReplay() {
		play.stop();
		replay = null;
		replayMessage = null;
	}

	async function start() {
		replay = null;
		run = new GameRun<RushPuzzle>('chess-rush', 'free', mode);
		message = null;
		try {
			const v = await run.start({ new: true });
			sounds.start();
			if (v.puzzle.puzzle) play.load(v.puzzle.puzzle);
		} catch (err) {
			message = { tone: 'redstone', text: errorText(err) };
		}
	}

	function finished() {
		play.stop();
		sounds.draw();
		refresh++;
		loadBest();
	}

	async function onmove(uci: string) {
		let ended = false;
		try {
			const res = (await play.play(
				uci,
				async (u) => {
					const v = await run.act<RushView>('rush', { uci: u });
					if (!v.result || !('san' in v.result)) {
						ended = true;
						throw new Error('over');
					}
					return v.result;
				},
				false
			)) as RushOutcome;
			if (res.status === 'right') return;
			if (res.status === 'solved') sounds.found();
			else sounds.loss();
			message = res.status === 'solved' ? { tone: 'grass', text: tr('Gelöst!', 'Solved!') } : { tone: 'redstone', text: tr('Daneben!', 'Missed!') };
			if (view?.run.status !== 'playing') {
				finished();
				return;
			}
			const next = res.next;
			if (next) setTimeout(() => play.load(next, true), res.status === 'solved' ? 250 : 700);
		} catch (err) {
			if (ended || view?.run.status !== 'playing') finished();
			else message = { tone: 'redstone', text: errorText(err) };
		}
	}

	async function stop() {
		await run.act<RushView>('rush', { end: true });
		finished();
	}

	function toggleSound() {
		muted = !muted;
		setMuted(muted);
	}

	const clock = (ms: number) => `${Math.floor(ms / 60000)}:${String(Math.floor((ms % 60000) / 1000)).padStart(2, '0')}`;
	const modeName = (id: string) => {
		const m = MODES.find((x) => x.id === id)!;
		return tr(m.name[0], m.name[1]);
	};
</script>

<svelte:head>
	<title>Puzzle Rush · {tr('Schach', 'Chess')} · Games · mrxmrq</title>
	<meta name="description" content={tr('Puzzle Rush: löse so viele Schach-Puzzles wie möglich, bevor die Zeit abläuft oder der dritte Fehler kommt.', 'Puzzle Rush: solve as many chess puzzles as you can before time runs out or the third miss comes.')} />
</svelte:head>

<GameShell {game} eyebrow={tr('Schach-Puzzles', 'Chess puzzles')} jumps={false} start={!account.user} fullscreen={!!account.user}>
	{#snippet status()}
		<Stat label={tr('Gelöst', 'Solved')} value={rush?.solved ?? 0} tone="redstone" live />
		{#if left !== null}<Stat label={tr('Zeit', 'Time')} value={clock(left)} live />{/if}
		<Stat label={tr('Fehler', 'Misses')} value={`${rush?.strikes ?? 0}/${STRIKES}`} />
		<MediaToggle kind="sound" on={!muted} onclick={toggleSound} />
	{/snippet}

	<div class="play">
		{#if !account.ready}
			<div class="loading" aria-busy="true"><span class="skeleton"></span></div>
		{:else if !account.user}
			<div class="box flat note">
				<p class="strong">{tr('Puzzle Rush gibt es mit Konto.', 'Puzzle Rush needs an account.')}</p>
				<p class="soft">{tr('Deine Rekorde zählen dann auf den Bestenlisten.', 'Your records then count on the leaderboards.')}</p>
				<a class="btn small" data-tone="redstone" href="/account/">{tr('Anmelden', 'Sign in')}</a>
			</div>
		{:else if replay}
			<PuzzleArena {play} startFen={replay.view.fen} onmove={onReplayMove}>
				{#snippet info()}
					<p class="eyebrow">{tr('Nachspielen', 'Replay')} · {replay!.index + 1}/{replay!.ids.length} · {tr('Wertung', 'rating')} {replay!.view.rating}</p>
					<h2 class="title">{toMove(play.color)}</h2>
					<p class="soft small">{tr('Ohne Wertung und ohne Uhr, so oft du willst.', 'Unrated and without a clock, as often as you like.')}</p>
				{/snippet}
				{#snippet side()}
					{#if replayMessage}<p class="flash" data-tone={replayMessage.tone ?? undefined} role="status">{replayMessage.text}</p>{/if}
					<div class="buttons">
						{#if replay!.status === 'playing'}
							<button class="btn small" disabled={play.busy} onclick={showReplaySolution}>{tr('Lösung zeigen', 'Show solution')}</button>
						{:else}
							<button class="btn small" disabled={play.busy} onclick={() => openReplay(replay!.ids, replay!.index)}>{tr('Nochmal', 'Again')}</button>
						{/if}
						{#if replay!.index + 1 < replay!.ids.length}
							<button class="btn small" data-tone="redstone" disabled={play.busy} onclick={() => openReplay(replay!.ids, replay!.index + 1)}>{tr('Nächstes', 'Next')}</button>
						{/if}
						<button class="btn small" onclick={closeReplay}>{tr('Zurück', 'Back')}</button>
					</div>
				{/snippet}
			</PuzzleArena>
		{:else if !view || !active}
			<div class="choose box">
				{#if view && !active && rush}
					<div class="over" data-tone="redstone">
						<p class="eyebrow">{modeName(view.run.difficulty ?? mode)} · {tr('vorbei', 'over')}</p>
						<p class="score num">{rush.solved}</p>
						<p>{rush.solved === 1 ? tr('Puzzle gelöst', 'puzzle solved') : tr('Puzzles gelöst', 'puzzles solved')}{best[view.run.difficulty ?? mode] === rush.solved && rush.solved > 0 ? tr(' · neuer Rekord!', ' · new record!') : ''}</p>
						<ol class="log" aria-label={tr('Deine Puzzles', 'Your puzzles')}>
							{#each rush.log as entry, i (i)}<li class:ok={entry.ok} title={`${entry.rating}`}>{entry.ok ? '✓' : '✗'}</li>{/each}
						</ol>
					</div>
					{#if missed.length}
						<div class="missed">
							<p class="strong">{tr('Verpasste Puzzles nachspielen', 'Replay the puzzles you missed')}</p>
							<div class="buttons">
								{#each missed as entry, i (entry.id)}
									<button class="btn small" onclick={() => openReplay(missed.map((e) => e.id), i)}>✗ {tr('Wertung', 'rating')} {entry.rating}</button>
								{/each}
							</div>
							{#if replayMessage}<p class="error" role="alert">{replayMessage.text}</p>{/if}
						</div>
					{/if}
				{/if}
				<div class="modes" role="radiogroup" aria-label={tr('Modus', 'Mode')}>
					{#each MODES as m (m.id)}
						<button class="mode" class:active={mode === m.id} role="radio" aria-checked={mode === m.id} onclick={() => (mode = m.id)}>
							<span class="mname">{tr(m.name[0], m.name[1])}</span>
							<span class="soft small">{tr(m.text[0], m.text[1])}</span>
							<span class="small">{tr('Rekord', 'Record')}: <strong class="num">{best[m.id] ?? '–'}</strong></span>
						</button>
					{/each}
				</div>
				<p class="soft small">{tr('Die Puzzles werden immer schwerer. Drei Fehler beenden die Runde.', 'The puzzles keep getting harder. Three misses end the run.')}</p>
				<button class="btn" data-tone="redstone" disabled={run.busy} onclick={start}>{view ? tr('Nochmal', 'Again') : 'Start'}</button>
				{#if message && !view}<p class="error" role="alert">{message.text}</p>{/if}
			</div>
		{:else if rush?.puzzle}
			<PuzzleArena {play} startFen={rush.puzzle.fen} {onmove}>
				{#snippet info()}
					<p class="eyebrow">Puzzle {rush.index + 1} · {tr('Wertung', 'rating')} {rush.puzzle?.rating}</p>
					<h2 class="title">{toMove(play.color)}</h2>
					<ol class="strikes" aria-label={tr('Fehler', 'Misses')}>
						{#each { length: STRIKES } as _, i (i)}<li class:hit={i < rush.strikes}>✗</li>{/each}
					</ol>
				{/snippet}
				{#snippet side()}
					{#if message}<p class="flash" data-tone={message.tone ?? undefined} role="status">{message.text}</p>{/if}
					<ol class="log" aria-label={tr('Deine Puzzles', 'Your puzzles')}>
						{#each rush.log as entry, i (i)}<li class:ok={entry.ok} title={`${entry.rating}`}>{entry.ok ? '✓' : '✗'}</li>{/each}
					</ol>
					<button class="btn small" onclick={stop}>{tr('Runde beenden', 'End the run')}</button>
				{/snippet}
			</PuzzleArena>
		{/if}
	</div>
</GameShell>

<section id="bestenlisten" class="band teeth" data-tone="redstone" aria-labelledby="boards-h">
	<BandDeco seed={91} count={5} />
	<div class="wrap">
		<div class="band-head" use:reveal>
			<div>
				<h2 id="boards-h" class="h-band">{tr('Bestenlisten', 'Leaderboards')}</h2>
				<p class="soft">{tr('Die beste Runde je Spieler und Modus', 'Every player’s best run per mode')}</p>
			</div>
		</div>
		<Leaderboard game="chess-rush" tone="redstone" {refresh} prefer={modeName(mode)} />
	</div>
</section>

<style>
	.play {
		display: flex;
		flex-direction: column;
		align-items: center;
		width: 100%;
	}

	.note,
	.choose {
		display: grid;
		gap: 12px;
		width: min(100%, 620px);
	}

	.note p,
	.choose p {
		margin: 0;
	}

	.choose > .btn,
	.note > .btn {
		justify-self: start;
		margin-block: 0 8px;
	}

	.loading .skeleton {
		display: block;
		width: min(90vw, 480px);
		aspect-ratio: 1;
	}

	.over {
		display: grid;
		gap: 6px;
		justify-items: center;
		padding: 14px;
		background: var(--tone);
		color: var(--on-tone);
		box-shadow: var(--bevel), var(--outline-thin);
		text-align: center;
	}

	.score {
		font-family: var(--font-display);
		font-size: 3rem;
		line-height: 1;
	}

	.modes {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
		gap: 10px;
	}

	.mode {
		display: grid;
		gap: 4px;
		padding: 12px;
		border: 0;
		background: var(--white);
		color: var(--ink);
		box-shadow: var(--outline-thin);
		font: inherit;
		text-align: left;
		cursor: pointer;
		margin: 2px;
	}

	.mode.active {
		background: color-mix(in srgb, var(--redstone) 22%, var(--white));
		box-shadow:
			var(--outline-thin),
			inset 4px 0 0 var(--redstone);
	}

	.mname {
		font-family: var(--font-display);
		text-transform: uppercase;
	}

	.title {
		font-family: var(--font-display);
		font-size: var(--pix-3);
		line-height: 1.2;
		text-transform: uppercase;
	}

	.strong {
		font-weight: 800;
	}

	.small {
		font-size: 0.85rem;
	}

	.error {
		color: var(--redstone);
		font-weight: 700;
	}

	.strikes {
		display: flex;
		gap: 6px;
		margin: 4px 0 0;
		padding: 0;
		list-style: none;
		font-family: var(--font-display);
		font-size: 1.3rem;
	}

	.strikes li {
		opacity: 0.25;
	}

	.strikes li.hit {
		color: var(--redstone);
		opacity: 1;
	}

	.flash {
		margin: 2px;
		padding: 8px 12px;
		font-weight: 800;
		box-shadow: var(--outline-thin);
	}

	.flash[data-tone] {
		background: var(--tone);
		color: var(--on-tone);
	}

	.log {
		display: flex;
		flex-wrap: wrap;
		gap: 4px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.log li {
		display: grid;
		place-items: center;
		width: 24px;
		height: 24px;
		background: var(--redstone);
		color: var(--on-tone);
		font-size: 0.8rem;
		font-weight: 800;
		box-shadow: var(--outline-thin);
	}

	.log li.ok {
		background: var(--grass);
	}

	.missed {
		display: grid;
		gap: 6px;
	}

	.buttons {
		display: flex;
		flex-wrap: wrap;
		gap: 0 6px;
	}

	.buttons .btn {
		margin-block: 0 8px;
	}

	.play .btn:disabled {
		cursor: default;
		filter: grayscale(1);
		opacity: 0.55;
		transform: none;
	}
</style>
