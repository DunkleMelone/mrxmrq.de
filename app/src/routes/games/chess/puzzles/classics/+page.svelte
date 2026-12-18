<script lang="ts">
	import { i18n, tr } from '$lib/i18n';
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { api, errorText } from '$lib/account.svelte';
	import { getGame } from '$lib/games';
	import { applyUci, germanSan, kingSquare, parseFen, PIECE_NAMES, squareIndex, type Board as BoardType } from '$lib/games/chess/board';
	import Board from '$lib/games/chess/Board.svelte';
	import { isMuted, setMuted, sounds } from '$lib/games/chess/sounds';
	import type { Color, PositionView } from '$lib/games/chess/types';
	import GameShell from '$lib/games/GameShell.svelte';
	import MediaToggle from '$lib/games/MediaToggle.svelte';
	import Stat from '$lib/games/Stat.svelte';
	import BandDeco from '$lib/minecraft/BandDeco.svelte';
	import { reveal } from '$lib/minecraft/reveal';

	/**
	 * Chess puzzles: find the forced mate. The server checks every move (as in the games: the
	 * browser has no chess rules) and answers with the defender's reply; progress (solved puzzles,
	 * the streak without mistakes) stays in this browser. The puzzle comes from ?p=<id>, without
	 * one the daily puzzle.
	 */
	const chess = getGame('chess')!;
	const game = { id: 'chess-classics', name: tr('Klassiker', 'Classics'), tone: chess.tone, icon: chess.icon };

	interface Summary {
		id: number;
		name: [string, string];
		source: string | null;
		mate: number;
		color: Color;
	}
	interface Detail extends Summary {
		position: PositionView;
	}
	interface MoveResult {
		status: 'right' | 'wrong' | 'solved';
		san: string;
		reply?: { uci: string; san: string };
		position: PositionView;
	}

	const KEY = 'chess:puzzles';
	interface Progress {
		solved: number[];
		streak: number;
		best: number;
	}

	function loadProgress(): Progress {
		try {
			const raw = JSON.parse(localStorage.getItem(KEY) ?? '{}');
			return { solved: Array.isArray(raw.solved) ? raw.solved.filter(Number.isInteger) : [], streak: Number(raw.streak) || 0, best: Number(raw.best) || 0 };
		} catch {
			return { solved: [], streak: 0, best: 0 };
		}
	}

	let progress = $state<Progress>({ solved: [], streak: 0, best: 0 });
	$effect(() => {
		progress = loadProgress();
	});
	function saveProgress() {
		try {
			localStorage.setItem(KEY, JSON.stringify(progress));
		} catch {
			// private mode: progress lasts this visit
		}
	}

	let list = $state<Summary[] | null>(null);
	let dailyId = $state<number | null>(null);
	let loadError = $state<string | null>(null);
	let filter = $state<number | 0>(0);

	let puzzle = $state<Detail | null>(null);
	let position = $state<PositionView | null>(null);
	let board = $state<BoardType>([]);
	let lastMove = $state<[number, number] | null>(null);
	/** the solver's accepted moves so far (UCI), sent with every new one */
	let played = $state<string[]>([]);
	/** all moves on the board so far, in SAN */
	let moves = $state<string[]>([]);
	let phase = $state<'play' | 'busy' | 'solved' | 'shown'>('play');
	let message = $state<{ tone: 'grass' | 'redstone' | 'gold' | null; text: string } | null>(null);
	/** a mistake, a hint or the solution: solving it no longer counts for the streak */
	let helped = $state(false);
	let hint = $state<string | null>(null);
	let muted = $state(false);
	let boardSize = $state(0);
	let timers: ReturnType<typeof setTimeout>[] = [];

	const sorted = $derived(list ? [...list].sort((a, b) => a.mate - b.mate || a.id - b.id) : []);
	const shown = $derived(filter ? sorted.filter((p) => p.mate === filter) : sorted);
	const legal = $derived(phase === 'play' && position ? position.legal : []);
	const inCheck = $derived(position?.check && phase !== 'shown' ? kingSquare(board, position.turn) : null);
	const solvedCount = $derived(list ? list.filter((p) => progress.solved.includes(p.id)).length : 0);
	const nextId = $derived.by(() => {
		if (!puzzle || !sorted.length) return null;
		const at = sorted.findIndex((p) => p.id === puzzle!.id);
		const after = [...sorted.slice(at + 1), ...sorted.slice(0, at)];
		return (after.find((p) => !progress.solved.includes(p.id)) ?? after[0])?.id ?? null;
	});

	const name = (p: Summary) => (i18n.lang === 'en' ? p.name[1] : p.name[0]);
	const colorName = (c: Color) => (c === 'white' ? tr('Weiß', 'White') : tr('Schwarz', 'Black'));
	const task = (p: Summary) =>
		p.mate === 1
			? tr(`${colorName(p.color)} zieht und setzt matt`, `${colorName(p.color)} to move and mate`)
			: tr(`${colorName(p.color)} zieht und setzt in ${p.mate} Zügen matt`, `${colorName(p.color)} to move and mate in ${p.mate}`);

	$effect(() => {
		muted = isMuted();
		api<{ puzzles: Summary[]; daily: number }>('chess/puzzles')
			.then((res) => {
				list = res.puzzles;
				dailyId = res.daily;
			})
			.catch((err) => (loadError = errorText(err)));
	});

	// the puzzle of the address, or the daily one
	$effect(() => {
		const wanted = Number(page.url.searchParams.get('p')) || dailyId;
		if (wanted && wanted !== puzzle?.id) open(wanted);
	});
	$effect(() => () => clearTimers());

	function clearTimers() {
		timers.forEach(clearTimeout);
		timers = [];
	}
	const later = (ms: number, fn: () => void) => timers.push(setTimeout(fn, ms));
	const squares = (uci: string): [number, number] => [squareIndex(uci.slice(0, 2)), squareIndex(uci.slice(2, 4))];

	async function open(id: number) {
		clearTimers();
		try {
			const detail = await api<Detail>(`chess/puzzles/${id}`);
			puzzle = detail;
			helped = false;
			reset();
			loadError = null;
		} catch (err) {
			loadError = errorText(err);
		}
	}

	function reset() {
		if (!puzzle) return;
		clearTimers();
		position = puzzle.position;
		board = parseFen(puzzle.position.fen);
		lastMove = null;
		played = [];
		moves = [];
		phase = 'play';
		message = null;
		hint = null;
	}

	function choose(id: number) {
		goto(`?p=${id}`, { noScroll: true, keepFocus: true });
	}

	function moveSound(san: string) {
		if (san.includes('+') || san.includes('#')) sounds.check();
		else if (san.includes('x')) sounds.capture();
		else sounds.move();
	}

	async function onmove(uci: string) {
		if (!puzzle || !position || phase !== 'play') return;
		const before = board;
		const beforeLast = lastMove;
		phase = 'busy';
		hint = null;
		board = applyUci(board, uci);
		lastMove = squares(uci);
		let res: MoveResult;
		try {
			res = await api<MoveResult>(`chess/puzzles/${puzzle.id}/moves`, { moves: [...played, uci] });
		} catch (err) {
			board = before;
			lastMove = beforeLast;
			phase = 'play';
			message = { tone: 'redstone', text: errorText(err) };
			return;
		}
		moveSound(res.san);
		if (res.status === 'wrong') {
			helped = true;
			progress.streak = 0;
			saveProgress();
			message = { tone: 'redstone', text: tr(`${germanSan(res.san)} ist nicht die Lösung. Versuch es noch einmal!`, `${res.san} is not the solution. Try again!`) };
			later(700, () => {
				board = before;
				lastMove = beforeLast;
				position = res.position;
				phase = 'play';
			});
			return;
		}
		played = [...played, uci];
		moves = [...moves, res.san];
		if (res.status === 'solved') {
			position = res.position;
			phase = 'solved';
			sounds.win();
			if (!progress.solved.includes(puzzle.id)) progress.solved = [...progress.solved, puzzle.id];
			if (!helped) {
				progress.streak += 1;
				progress.best = Math.max(progress.best, progress.streak);
			}
			saveProgress();
			message = { tone: 'grass', text: helped ? tr('Schachmatt! Gelöst.', 'Checkmate! Solved.') : tr('Schachmatt! Auf Anhieb gelöst.', 'Checkmate! Solved at the first try.') };
			return;
		}
		message = { tone: 'gold', text: tr('Richtig! Weiter so.', 'Right! Keep going.') };
		const reply = res.reply!;
		later(450, () => {
			board = applyUci(board, reply.uci);
			lastMove = squares(reply.uci);
			moves = [...moves, reply.san];
			position = res.position;
			moveSound(reply.san);
			phase = 'play';
		});
	}

	async function showHint() {
		if (!puzzle || phase !== 'play') return;
		try {
			const res = await api<{ line: string[] }>(`chess/puzzles/${puzzle.id}/solution`);
			const next = res.line[played.length * 2];
			const from = next.slice(0, 2);
			const type = board[squareIndex(from)].toLowerCase();
			helped = true;
			hint = tr(`Zieh mit ${type === 'q' ? 'der' : 'dem'} ${PIECE_NAMES[type]} von ${from}.`, `Move the ${PIECE_NAMES[type]} on ${from}.`);
		} catch (err) {
			message = { tone: 'redstone', text: errorText(err) };
		}
	}

	async function showSolution() {
		if (!puzzle) return;
		let res: { line: string[]; san: string[] };
		try {
			res = await api<{ line: string[]; san: string[] }>(`chess/puzzles/${puzzle.id}/solution`);
		} catch (err) {
			message = { tone: 'redstone', text: errorText(err) };
			return;
		}
		reset();
		helped = true;
		phase = 'shown';
		message = { tone: null, text: tr('So geht die Lösung.', 'This is the solution.') };
		res.line.forEach((uci, i) =>
			later(700 * (i + 1), () => {
				board = applyUci(board, uci);
				lastMove = squares(uci);
				moves = [...moves, res.san[i]];
				moveSound(res.san[i]);
			})
		);
	}

	function toggleSound() {
		muted = !muted;
		setMuted(muted);
	}

	/** "1. Sf7#" or "1… Dh4#": move numbers count from the solver's first move */
	const numbered = $derived.by(() => {
		if (!puzzle) return [];
		const black = puzzle.color === 'black';
		return moves.map((san, i) => {
			const mine = i % 2 === 0;
			const n = Math.floor(i / 2) + 1;
			const prefix = mine ? `${n}${black ? '…' : '.'} ` : '';
			return { text: prefix + germanSan(san), mine };
		});
	});

	const FILTERS = [0, 1, 2, 3] as const;
</script>

<svelte:head>
	<title>{tr('Schach-Klassiker', 'Chess classics')} · Games · mrxmrq</title>
	<meta
		name="description"
		content={tr(
			'Schach-Puzzles: finde das erzwungene Matt in 1, 2 oder 3 Zügen, mit Stellungen aus berühmten Partien und klassischen Mattbildern.',
			'Chess puzzles: find the forced mate in 1, 2 or 3 moves, with positions from famous games and classic mating patterns.'
		)} />
</svelte:head>

<GameShell {game} eyebrow={tr('Schach-Puzzles', 'Chess puzzles')} jumps={false} fullscreen>
	{#snippet status()}
		<Stat label={tr('Gelöst', 'Solved')} value={list ? `${solvedCount}/${list.length}` : '–'} tone={game.tone} />
		<Stat label={tr('Serie', 'Streak')} value={progress.streak} />
		<Stat label={tr('Beste Serie', 'Best streak')} value={progress.best} />
		<MediaToggle kind="sound" on={!muted} onclick={toggleSound} />
	{/snippet}

	<div class="play">
		{#if loadError && !puzzle}
			<div class="box flat note" role="alert">
				<p class="strong">{loadError}</p>
				<a class="btn small" data-tone={game.tone} href="/games/chess/">{tr('Zur Schach-Übersicht', 'To the chess overview')}</a>
			</div>
		{:else if !puzzle || !position}
			<div class="loading" aria-busy="true" aria-label={tr('Lädt', 'Loading')}><span class="skeleton"></span></div>
		{:else}
			<div class="arena">
				<div class="status box flat">
					<p class="eyebrow">
						{tr('Puzzle', 'Puzzle')} {puzzle.id}{puzzle.id === dailyId ? tr(' · Klassiker des Tages', ' · Classic of the day') : ''}{progress.solved.includes(puzzle.id) ? tr(' · gelöst', ' · solved') : ''}
					</p>
					<h2 class="title">{name(puzzle)}</h2>
					{#if puzzle.source}<p class="soft small">{puzzle.source}</p>{/if}
					<p class="strong task">{task(puzzle)}</p>
				</div>

				<div class="board-col" style:--board={boardSize ? `${boardSize}px` : '100%'}>
					<div class="board-wrap">
						<Board {board} orientation={puzzle.color} {legal} {lastMove} check={inCheck} bind:size={boardSize} {onmove} />
					</div>
				</div>

				<div class="side-col">
					<div class="feedback box flat" data-tone={message?.tone ?? undefined} role="status" aria-live="polite">
						{#if message}
							<p class="strong">{message.text}</p>
						{:else}
							<p class="soft">{tr('Zieh eine Figur: klicken, ziehen oder mit der Tastatur.', 'Move a piece: click, drag or use the keyboard.')}</p>
						{/if}
						{#if hint}<p class="hint">{tr('Tipp:', 'Hint:')} {hint}</p>{/if}
					</div>

					{#if numbered.length}
						<ol class="moves" aria-label={tr('Züge', 'Moves')}>
							{#each numbered as move, i (i)}<li class:mine={move.mine}>{move.text}</li>{/each}
						</ol>
					{/if}

					<div class="buttons">
						{#if phase === 'solved' || phase === 'shown'}
							{#if nextId}<button class="btn small" data-tone="grass" onclick={() => choose(nextId!)}>{tr('Nächstes Puzzle', 'Next puzzle')}</button>{/if}
							<button class="btn small" onclick={reset}>{tr('Nochmal', 'Again')}</button>
						{:else}
							<button class="btn small" disabled={phase !== 'play' || !!hint} onclick={showHint}>{tr('Tipp', 'Hint')}</button>
							<button class="btn small" disabled={phase !== 'play'} onclick={showSolution}>{tr('Lösung zeigen', 'Show solution')}</button>
							{#if played.length}<button class="btn small" disabled={phase !== 'play'} onclick={reset}>{tr('Von vorn', 'Start over')}</button>{/if}
						{/if}
					</div>
					<p class="soft small">
						{tr(
							'Die Serie zählt Puzzles, die du ohne Fehler, Tipp oder Lösung schaffst. Dein Fortschritt bleibt in diesem Browser.',
							'The streak counts puzzles you solve without a mistake, hint or the solution. Your progress stays in this browser.'
						)}
					</p>
				</div>
			</div>
		{/if}
	</div>
</GameShell>

<section id="alle" class="band teeth" data-tone={game.tone} aria-labelledby="all-h">
	<BandDeco seed={64} count={5} />
	<div class="wrap">
		<div class="band-head" use:reveal>
			<div>
				<h2 id="all-h" class="h-band">{tr('Alle Klassiker', 'All classics')}</h2>
				<p class="soft">{tr('Klassische Mattbilder und Stellungen aus berühmten Partien. Ohne Wertung, beliebig oft.', 'Classic mating patterns and positions from famous games. Unrated, as often as you like.')}</p>
			</div>
		</div>
		<div class="box" use:reveal={false}>
			<div class="filters" role="group" aria-label={tr('Filter', 'Filter')}>
				{#each FILTERS as f (f)}
					<button class="chip" class:active={filter === f} aria-pressed={filter === f} onclick={() => (filter = f)}>
						{f === 0 ? tr('Alle', 'All') : tr(`Matt in ${f}`, `Mate in ${f}`)}
					</button>
				{/each}
			</div>
			{#if !list}
				<span class="skeleton line"></span>
			{:else}
				<ul class="grid">
					{#each shown as p (p.id)}
						<li>
							<button class="pick" class:current={p.id === puzzle?.id} class:done={progress.solved.includes(p.id)} onclick={() => { choose(p.id); window.scrollTo({ top: 0, behavior: 'smooth' }); }}>
								<span class="num">{p.id}</span>
								<span class="pname">{name(p)}</span>
								<span class="meta">
									{tr(`Matt in ${p.mate}`, `Mate in ${p.mate}`)} · {colorName(p.color)}{p.id === dailyId ? ' · ★' : ''}{progress.solved.includes(p.id) ? ' · ✓' : ''}
								</span>
							</button>
						</li>
					{/each}
				</ul>
			{/if}
		</div>
	</div>
</section>

<style>
	.play {
		display: flex;
		flex-direction: column;
		align-items: center;
		width: 100%;
	}

	.note {
		width: min(100%, 520px);
	}

	.note p {
		margin: 0 0 8px;
	}

	.loading .skeleton {
		display: block;
		width: min(90vw, 480px);
		aspect-ratio: 1;
	}

	.arena {
		display: grid;
		grid-template-areas: 'status' 'board' 'side';
		grid-template-columns: minmax(0, 1fr);
		gap: 10px;
		width: 100%;
		min-width: 0;
		max-width: 980px;
	}

	@media (min-width: 900px) {
		.arena {
			grid-template-areas: 'board status' 'board side';
			grid-template-columns: minmax(0, 1fr) 300px;
			grid-template-rows: auto 1fr;
			align-items: start;
			gap: 10px 24px;
		}
	}

	.status {
		grid-area: status;
		display: grid;
		gap: 4px;
		margin: 2px;
	}

	.status p,
	.status h2 {
		margin: 0;
	}

	.title {
		font-family: var(--font-display);
		font-size: var(--pix-3);
		line-height: 1.2;
		text-transform: uppercase;
	}

	.task {
		margin-top: 4px !important;
	}

	.strong {
		font-weight: 800;
	}

	.small {
		font-size: 0.85rem;
	}

	.board-col {
		grid-area: board;
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		justify-items: center;
		width: min(100%, max(300px, calc(var(--room) - 40px)));
		justify-self: center;
	}

	.board-wrap {
		position: relative;
		width: 100%;
	}

	.side-col {
		grid-area: side;
		display: grid;
		gap: 10px;
		align-content: start;
	}

	.side-col > p {
		margin: 0;
	}

	.feedback {
		display: grid;
		gap: 6px;
		margin: 2px;
	}

	.feedback[data-tone] {
		background: var(--tone);
		color: var(--on-tone);
	}

	.feedback p {
		margin: 0;
	}

	.hint {
		font-weight: 700;
	}

	.moves {
		display: flex;
		flex-wrap: wrap;
		gap: 4px 10px;
		margin: 0;
		padding: 0;
		list-style: none;
		font-family: var(--font-display);
	}

	.moves li:not(.mine) {
		opacity: 0.7;
	}

	.buttons {
		display: flex;
		flex-wrap: wrap;
		gap: 0 6px;
	}

	.buttons .btn {
		flex: 1 1 auto;
		margin-block: 0 8px;
	}

	.play .btn:disabled {
		cursor: default;
		filter: grayscale(1);
		opacity: 0.55;
		transform: none;
	}

	.filters {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
		margin-bottom: 14px;
	}

	.filters .chip {
		cursor: pointer;
		border: 0;
		font: inherit;
		font-weight: 800;
	}

	.filters .chip.active {
		background: var(--emerald);
		color: var(--on-tone);
	}

	.grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
		gap: 10px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.pick {
		display: grid;
		gap: 2px;
		width: 100%;
		padding: 10px 12px;
		border: 0;
		background: var(--white);
		color: var(--ink);
		box-shadow: var(--outline-thin);
		font: inherit;
		text-align: left;
		cursor: pointer;
	}

	.pick:hover,
	.pick:focus-visible {
		background: var(--paper-2);
	}

	.pick.done {
		box-shadow:
			var(--outline-thin),
			inset 4px 0 0 var(--grass);
	}

	.pick.current {
		background: color-mix(in srgb, var(--emerald) 22%, var(--white));
	}

	.pick .num {
		font-size: 0.75rem;
		opacity: 0.7;
	}

	.pname {
		font-weight: 800;
	}

	.meta {
		font-size: 0.8rem;
		font-weight: 600;
		opacity: 0.8;
	}

	.line {
		display: block;
		height: 44px;
	}
</style>
