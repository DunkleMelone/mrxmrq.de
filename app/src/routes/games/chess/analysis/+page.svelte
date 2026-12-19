<script lang="ts">
	import { tr } from '$lib/i18n';
	import { page } from '$app/state';
	import { untrack } from 'svelte';
	import { account, api, errorText } from '$lib/account.svelte';
	import { getGame } from '$lib/games';
	import {
		evalText,
		GRADE_COLORS,
		GRADE_NAMES,
		GRADE_SIGNS,
		GRADES,
		graphPath,
		moveComment,
		whiteShare,
		type Analysis
	} from '$lib/games/chess/analysis';
	import { germanSan, kingSquare, positions, resultText, squareIndex } from '$lib/games/chess/board';
	import Board from '$lib/games/chess/Board.svelte';
	import { chessSeats, playHref } from '$lib/games/chess/connection.svelte';
	import type { Color, GameView } from '$lib/games/chess/types';
	import GameShell from '$lib/games/GameShell.svelte';
	import Stat from '$lib/games/Stat.svelte';

	const game = getGame('chess')!;

	let gid = $state<string | null>(null);
	let view = $state<GameView | null>(null);
	let analysis = $state<Analysis | null>(null);
	let problem = $state<string | null>(null);
	let ply = $state(0);
	let flipped = $state(false);
	let showBest = $state(true);

	// the game comes from ?game= (only known in the browser: the page is prerendered)
	$effect(() => {
		if (!account.ready) return;
		const id = page.url.searchParams.get('game')?.trim().toUpperCase() ?? '';
		untrack(() => load(id));
	});

	async function load(id: string) {
		gid = id || null;
		view = null;
		analysis = null;
		problem = null;
		ply = 0;
		if (!id) {
			problem = tr('Hier fehlt der Code der Partie.', 'The game’s code is missing here.');
			return;
		}
		const token = chessSeats.get(id);
		try {
			const res = await api<{ game: GameView; analysis: Analysis }>(
				`chess/games/${encodeURIComponent(id)}/analysis`,
				undefined,
				token ? { 'x-chess-token': token } : {}
			);
			view = res.game;
			analysis = res.analysis;
			flipped = res.game.you === 'black';
		} catch (err) {
			problem = errorText(err);
		}
	}

	const san = $derived(view?.position.san ?? []);
	const uci = $derived(view?.position.uci ?? []);
	const boards = $derived(positions(uci));
	const last = $derived(san.length);
	const board = $derived(boards[ply] ?? boards[0]);
	const here = $derived(analysis?.positions[ply] ?? null);
	const orientation = $derived<Color>(flipped ? 'black' : 'white');
	const lastMove = $derived<[number, number] | null>(ply > 0 ? [squareIndex(uci[ply - 1].slice(0, 2)), squareIndex(uci[ply - 1].slice(2, 4))] : null);
	const inCheck = $derived(ply > 0 && san[ply - 1]?.match(/[+#]$/) ? kingSquare(board, ply % 2 ? 'black' : 'white') : null);
	const guides = $derived(
		showBest && here?.best ? [{ from: squareIndex(here.best.slice(0, 2)), to: squareIndex(here.best.slice(2, 4)) }] : []
	);
	const graded = $derived(ply > 0 && analysis ? analysis.moves[ply - 1] : null);
	const badge = $derived(
		graded && lastMove
			? { sq: lastMove[1], sign: GRADE_SIGNS[graded.grade], tone: GRADE_COLORS[graded.grade], label: GRADE_NAMES[graded.grade] }
			: null
	);
	const share = $derived(here ? whiteShare(here) : 50);
	const graphWidth = $derived(Math.max(1, last) * 4);
	const result = $derived(view ? resultText(view) : null);
	const rows = $derived(Array.from({ length: Math.ceil(san.length / 2) }, (_, i) => i));

	function go(to: number) {
		ply = Math.max(0, Math.min(last, to));
	}

	function onkeydown(event: KeyboardEvent) {
		if (!analysis || (event.target as HTMLElement).closest('input, textarea, [role=grid]')) return;
		const keys: Record<string, number> = { ArrowLeft: ply - 1, ArrowRight: ply + 1, Home: 0, End: last };
		if (event.key in keys) {
			event.preventDefault();
			go(keys[event.key]);
		}
	}

	function onGraph(event: PointerEvent) {
		const box = (event.currentTarget as SVGElement).getBoundingClientRect();
		go(Math.round(((event.clientX - box.left) / box.width) * last));
	}

	const sideName = (c: Color) => view?.[c].name ?? '';
</script>

<svelte:window {onkeydown} />

<svelte:head>
	<title>{tr('Partie-Analyse', 'Game review')} · Games · mrxmrq</title>
</svelte:head>

<GameShell {game} eyebrow={tr('Partie-Analyse', 'Game review')} jumps={false} fullscreen={!!analysis}>
	{#snippet status()}
		{#if analysis}
			<Stat label={tr(`Genauigkeit ${sideName('white')}`, `Accuracy ${sideName('white')}`)} value={analysis.accuracy.white ?? '–'} tone={game.tone} />
			<Stat label={tr(`Genauigkeit ${sideName('black')}`, `Accuracy ${sideName('black')}`)} value={analysis.accuracy.black ?? '–'} />
		{/if}
	{/snippet}

	{#if problem}
		<div class="box flat note" role="alert">
			<p class="strong">{problem}</p>
			<a class="btn small" data-tone={game.tone} href="/games/chess/">{tr('Zur Schach-Übersicht', 'To the chess overview')}</a>
		</div>
	{:else if !analysis || !view}
		<div class="box flat note" role="status">
			<p class="strong">{tr('Stockfish analysiert die Partie …', 'Stockfish is reviewing the game …')}</p>
			<p>{tr('Beim ersten Mal dauert das ein paar Sekunden, danach ist die Analyse gespeichert.', 'The first time takes a few seconds; after that the review is stored.')}</p>
		</div>
	{:else}
		<div class="review">
			<div class="board-col">
				<p class="side top">{sideName(flipped ? 'white' : 'black')}</p>
				<div class="with-bar">
					<div class="evalbar" class:flipped role="img" aria-label={tr(`Bewertung ${evalText(here!)}`, `Evaluation ${evalText(here!)}`)}>
						<div class="white" style:height="{share}%"></div>
						<span class="value" class:dark={share < 50}>{evalText(here!)}</span>
					</div>
					<div class="board-box">
						<Board {board} {orientation} {lastMove} check={inCheck} {guides} {badge} />
					</div>
				</div>
				<p class="side bottom">{sideName(flipped ? 'black' : 'white')}</p>

				<div class="nav" role="group" aria-label={tr('Durch die Partie', 'Through the game')}>
					<button class="btn small" onclick={() => go(0)} disabled={ply === 0} aria-label={tr('Zum Anfang', 'To the start')}>⏮</button>
					<button class="btn small" onclick={() => go(ply - 1)} disabled={ply === 0} aria-label={tr('Zurück', 'Back')}>◀</button>
					<button class="btn small" onclick={() => go(ply + 1)} disabled={ply === last} aria-label={tr('Weiter', 'Forward')}>▶</button>
					<button class="btn small" onclick={() => go(last)} disabled={ply === last} aria-label={tr('Zum Ende', 'To the end')}>⏭</button>
					<button class="btn small" onclick={() => (flipped = !flipped)}>{tr('Brett drehen', 'Flip board')}</button>
					<label class="check"><input type="checkbox" bind:checked={showBest} /> {tr('Bester Zug', 'Best move')}</label>
				</div>
			</div>

			<div class="side-col">
				<div class="box flat comment" data-tone={graded ? undefined : game.tone} style:--grade={graded ? GRADE_COLORS[graded.grade] : null}>
					<p class="eyebrow">{ply === 0 ? tr('Start', 'Start') : tr(`Zug ${Math.ceil(ply / 2)}${ply % 2 ? '' : ' …'}`, `Move ${Math.ceil(ply / 2)}${ply % 2 ? '' : ' …'}`)}</p>
					<p class="strong">{moveComment(analysis, san, ply, germanSan)}</p>
					{#if here?.bestSan && ply < last}
						<p class="small">{tr(`Stockfish jetzt${showBest ? ' (grüner Pfeil)' : ''}: ${germanSan(here.bestSan)} (${evalText(here)})`, `Stockfish now${showBest ? ' (green arrow)' : ''}: ${here.bestSan} (${evalText(here)})`)}</p>
					{/if}
				</div>

				<svg class="graph" viewBox="0 0 {graphWidth} 100" preserveAspectRatio="none" role="img" aria-label={tr('Verlauf der Bewertung', 'Evaluation over the game')} onpointerdown={onGraph}>
					<rect width={graphWidth} height="100" class="black-area" />
					<path d={graphPath(analysis.positions, graphWidth)} class="white-area" />
					<line x1="0" x2={graphWidth} y1="50" y2="50" class="mid" />
					{#each analysis.moves as move, i (i)}
						{#if move.grade === 'blunder' || move.grade === 'mistake'}
							<circle cx={(i + 1) * (graphWidth / Math.max(1, last))} cy={100 - whiteShare(analysis.positions[i + 1])} r="2.2" fill={GRADE_COLORS[move.grade]} />
						{/if}
					{/each}
					<line x1={ply * (graphWidth / Math.max(1, last))} x2={ply * (graphWidth / Math.max(1, last))} y1="0" y2="100" class="now" />
				</svg>

				<table class="summary">
					<thead>
						<tr><th></th><th>{sideName('white')}</th><th>{sideName('black')}</th></tr>
					</thead>
					<tbody>
						{#each GRADES as g (g)}
							<tr>
								<th><span class="sign" style:--grade={GRADE_COLORS[g]}>{GRADE_SIGNS[g]}</span> {GRADE_NAMES[g]}</th>
								<td>{analysis.counts.white[g]}</td>
								<td>{analysis.counts.black[g]}</td>
							</tr>
						{/each}
					</tbody>
				</table>

				<ol class="moves" aria-label={tr('Züge', 'Moves')}>
					{#each rows as r (r)}
						<li>
							<span class="no">{r + 1}.</span>
							{#each [2 * r, 2 * r + 1] as i (i)}
								{#if san[i]}
									{@const g = analysis.moves[i].grade}
									<button class="move" class:on={ply === i + 1} onclick={() => go(i + 1)} title={GRADE_NAMES[g]}>
										{germanSan(san[i])}{#if g !== 'best' && g !== 'excellent' && g !== 'good'}<span class="mark" style:color={GRADE_COLORS[g]}>{GRADE_SIGNS[g]}</span>{/if}
									</button>
								{/if}
							{/each}
						</li>
					{/each}
				</ol>

				<p class="foot">
					{#if result}{result.title}{result.reason ? ` · ${result.reason}` : ''} · {/if}
					{tr(`Stockfish, Tiefe ${analysis.depth}`, `Stockfish, depth ${analysis.depth}`)} ·
					<a href={playHref(gid ?? '')}>{tr('Zur Partie', 'To the game')}</a>
				</p>
			</div>
		</div>
	{/if}
</GameShell>

<style>
	.note {
		display: grid;
		gap: 10px;
		justify-items: start;
		max-width: 560px;
		margin: 24px auto;
	}

	.review {
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(260px, 340px);
		gap: 20px;
		align-items: start;
	}

	@media (max-width: 860px) {
		.review {
			grid-template-columns: minmax(0, 1fr);
		}
	}

	.board-col {
		display: grid;
		gap: 6px;
		width: min(100%, max(300px, calc(var(--room) - 40px)));
		justify-self: center;
	}

	.side {
		margin: 0;
		font-weight: 800;
	}

	.with-bar {
		display: grid;
		grid-template-columns: 22px minmax(0, 1fr);
		gap: 8px;
	}

	.board-box {
		min-width: 0;
	}

	/* the eval bar: White's share from the bottom (from the top when the board is flipped) */
	.evalbar {
		position: relative;
		display: flex;
		flex-direction: column;
		justify-content: flex-end;
		overflow: hidden;
		background: #403d39;
		box-shadow: 0 0 0 var(--px) var(--line);
	}

	.evalbar.flipped {
		justify-content: flex-start;
	}

	.evalbar .white {
		background: #f4f1ea;
		transition: height 0.25s ease;
	}

	.evalbar .value {
		position: absolute;
		bottom: 4px;
		left: 0;
		right: 0;
		color: #403d39;
		font-size: 10px;
		font-weight: 900;
		text-align: center;
		writing-mode: vertical-rl;
		transform: rotate(180deg);
	}

	.evalbar .value.dark {
		top: 4px;
		bottom: auto;
		color: #f4f1ea;
	}

	.evalbar.flipped .value {
		top: 4px;
		bottom: auto;
	}

	.evalbar.flipped .value.dark {
		top: auto;
		bottom: 4px;
	}

	.nav {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
		align-items: center;
		justify-content: center;
		margin-top: 6px;
	}

	.check {
		display: inline-flex;
		gap: 6px;
		align-items: center;
		font-weight: 700;
	}

	.side-col {
		display: grid;
		gap: 12px;
		align-content: start;
	}

	.comment {
		display: grid;
		gap: 4px;
		border-left: 6px solid var(--grade, transparent);
	}

	.comment p {
		margin: 0;
	}

	.graph {
		width: 100%;
		height: 90px;
		cursor: pointer;
		box-shadow: 0 0 0 var(--px) var(--line);
		touch-action: none;
	}

	.black-area {
		fill: #403d39;
	}

	.white-area {
		fill: #f4f1ea;
	}

	.mid {
		stroke: #8b8580;
		stroke-width: 0.6;
		vector-effect: non-scaling-stroke;
	}

	.now {
		stroke: var(--diamond, #3cc);
		stroke-width: 2;
		vector-effect: non-scaling-stroke;
	}

	.summary {
		width: 100%;
		border-collapse: collapse;
		font-size: 0.9rem;
	}

	.summary th,
	.summary td {
		padding: 3px 6px;
		text-align: left;
	}

	.summary td {
		font-weight: 800;
		text-align: center;
		font-variant-numeric: tabular-nums;
	}

	.summary thead th {
		text-align: center;
	}

	.sign {
		display: inline-grid;
		place-items: center;
		width: 20px;
		height: 20px;
		border-radius: 50%;
		background: var(--grade);
		color: #fff;
		font-size: 10px;
		font-weight: 900;
	}

	.moves {
		display: grid;
		gap: 2px;
		max-height: 280px;
		overflow: auto;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.moves li {
		display: grid;
		grid-template-columns: 34px 1fr 1fr;
		align-items: center;
	}

	.no {
		color: var(--muted, #888);
		font-variant-numeric: tabular-nums;
	}

	.move {
		padding: 2px 6px;
		border: 0;
		background: transparent;
		color: inherit;
		font: inherit;
		font-weight: 700;
		text-align: left;
		cursor: pointer;
	}

	.move.on {
		background: color-mix(in srgb, var(--gold) 55%, transparent);
	}

	.mark {
		margin-left: 2px;
		font-weight: 900;
	}

	.foot {
		margin: 0;
		font-size: 0.85rem;
	}
</style>
