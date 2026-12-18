<script lang="ts">
	import { parts, PIECE_SIZE } from './pieces';

	/** One piece ('K' white king, 'q' black queen, …), as big as its box. */
	let { piece }: { piece: string } = $props();

	const id = $props.id();
	const list = $derived(parts(piece));
	const black = $derived(piece === piece.toLowerCase());
</script>

<svg class="piece" class:black viewBox="0 0 {PIECE_SIZE} {PIECE_SIZE}" aria-hidden="true">
	<defs>
		<!-- light from the left: each part is a little darker on its right -->
		<linearGradient id="{id}-fill" x1="0" x2="1" y1="0" y2="0">
			<stop offset="0.55" style="stop-color: var(--lit)" />
			<stop offset="1" style="stop-color: var(--shade)" />
		</linearGradient>
	</defs>
	{#each list as part, i (i)}
		<path class={part.kind} d={part.d} fill={part.kind === 'body' ? `url(#${id}-fill)` : undefined} />
	{/each}
</svg>

<style>
	/* fixed colours: the pieces look the same in both themes */
	.piece {
		--lit: #ffffff;
		--shade: #d9d4cf;
		--line: #4d4846;
		display: block;
		width: 100%;
		height: 100%;
		overflow: visible;
		filter: drop-shadow(0 1.5px 0 rgb(0 0 0 / 0.16));
	}

	.black {
		--lit: #64605d;
		--shade: #45413f;
		--line: #2a2726;
	}

	path {
		stroke: var(--line);
		stroke-width: 1.5;
		stroke-linejoin: round;
		stroke-linecap: round;
	}

	.line {
		fill: none;
	}

	.dot {
		fill: var(--line);
		stroke: none;
	}
</style>
