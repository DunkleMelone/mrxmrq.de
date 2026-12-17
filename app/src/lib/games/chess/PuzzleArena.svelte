<script lang="ts">
	import { tr } from '$lib/i18n';
	import type { Snippet } from 'svelte';
	import Board from './Board.svelte';
	import { numberedMoves, type PuzzlePlay } from './puzzle.svelte';

	/**
	 * The playing area of a puzzle mode: the board (the solver's colour at the bottom) and the
	 * moves, with the mode's own parts around it: `info` above the side column (what to do),
	 * `side` below the moves (feedback, buttons), `over` on top of the board (a result).
	 */
	let {
		play,
		startFen,
		onmove,
		info,
		side,
		over
	}: {
		play: PuzzlePlay;
		/** the first position on the board, for the move numbers */
		startFen?: string;
		onmove: (uci: string) => void;
		info?: Snippet;
		side?: Snippet;
		over?: Snippet;
	} = $props();

	let boardSize = $state(0);
	const numbered = $derived(numberedMoves(play.moves, startFen));
	const marked = $derived<[number, number] | null>(play.hint !== null ? [play.hint, play.hint] : play.lastMove);
</script>

<div class="arena">
	{#if info}<div class="status box flat">{@render info()}</div>{/if}

	<div class="board-col" style:--board={boardSize ? `${boardSize}px` : '100%'}>
		<div class="board-wrap">
			<Board board={play.board} orientation={play.color} legal={play.legal} lastMove={marked} check={play.check} bind:size={boardSize} {onmove} />
			{#if over}{@render over()}{/if}
		</div>
	</div>

	<div class="side-col">
		{#if numbered.length}
			<ol class="moves" aria-label={tr('Züge', 'Moves')}>
				{#each numbered as move, i (i)}<li class:mine={move.mine} class:wrong={move.wrong}>{move.text}</li>{/each}
			</ol>
		{/if}
		{#if side}{@render side()}{/if}
	</div>
</div>

<style>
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

	.status :global(p),
	.status :global(h2) {
		margin: 0;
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

	.side-col :global(> p) {
		margin: 0;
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

	.moves li.wrong {
		color: var(--redstone);
		text-decoration: line-through 2px;
		opacity: 1;
	}
</style>
