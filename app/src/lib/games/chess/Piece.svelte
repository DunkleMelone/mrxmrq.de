<script lang="ts">
	import { sprite, SPRITE_SIZE } from './pieces';

	/** One pixel piece ('K' white king, 'q' black queen, …), as big as its box. */
	let { piece }: { piece: string } = $props();

	const parts = $derived(sprite(piece));
	const black = $derived(piece === piece.toLowerCase());
</script>

<svg class="piece" class:black viewBox="0 0 {SPRITE_SIZE} {SPRITE_SIZE}" shape-rendering="crispEdges" aria-hidden="true">
	<path class="o" d={parts.o} />
	<path class="f" d={parts.f} />
	<path class="s" d={parts.s} />
	<path class="h" d={parts.h} />
</svg>

<style>
	/* fixed colours: the pieces look the same in both themes */
	.piece {
		--o: #26211c;
		--h: #ffffff;
		--f: #f0ebe1;
		--s: #c9bfae;
		display: block;
		width: 100%;
		height: 100%;
		filter: drop-shadow(0 2px 0 rgb(0 0 0 / 0.18));
	}

	.black {
		--o: #121010;
		--h: #8f8780;
		--f: #625b55;
		--s: #433d38;
	}

	.o {
		fill: var(--o);
	}

	.f {
		fill: var(--f);
	}

	.s {
		fill: var(--s);
	}

	.h {
		fill: var(--h);
	}
</style>
