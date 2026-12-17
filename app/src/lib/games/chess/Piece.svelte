<script lang="ts">
	import { parts } from './pieces';

	/** One chess piece ('K' white king, 'q' black queen, …), as big as its box. */
	let { piece }: { piece: string } = $props();

	const id = $props.id();
	const shapes = $derived(parts(piece));
	const black = $derived(piece === piece.toLowerCase());
</script>

<svg class="piece" class:black viewBox="4 3 92 92" aria-hidden="true">
	<defs>
		<!-- lit from the left: a soft shade across every part -->
		<linearGradient id="shade-{id}" x1="0" x2="1" y1="0" y2="0.35">
			<stop offset="0" style="stop-color: var(--light)" />
			<stop offset="0.55" style="stop-color: var(--fill)" />
			<stop offset="1" style="stop-color: var(--dark)" />
		</linearGradient>
	</defs>
	{#each shapes as part, i (i)}
		{#if part.kind === 'body'}
			<path class="body" d={part.d} fill="url(#shade-{id})" />
		{:else if part.kind === 'line'}
			<path class="line" d={part.d} />
		{:else}
			<path class="dot" d={part.d} />
		{/if}
	{/each}
</svg>

<style>
	/* fixed colours: the pieces look the same in both themes */
	.piece {
		--light: #ffffff;
		--fill: #f1ece2;
		--dark: #c9c0b1;
		--edge: #2b2520;
		--mark: #2b2520;
		display: block;
		width: 100%;
		height: 100%;
		overflow: visible;
		filter: drop-shadow(0 1.5px 0 rgb(0 0 0 / 0.22));
	}

	.black {
		--light: #6f6a66;
		--fill: #4a4542;
		--dark: #2a2624;
		--edge: #0e0c0b;
		--mark: #b5aea7;
	}

	.body {
		stroke: var(--edge);
		stroke-width: 3.2;
		stroke-linejoin: round;
		stroke-linecap: round;
	}

	.line {
		fill: none;
		stroke: var(--mark);
		stroke-width: 2.6;
		stroke-linecap: round;
	}

	.dot {
		fill: var(--mark);
	}
</style>
