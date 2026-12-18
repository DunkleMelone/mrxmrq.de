<script lang="ts">
	import { tr } from '$lib/i18n';
	/**
	 * The sound or camera switch of a multiplayer game: a pixel speaker with sound waves (or a red
	 * cross) or a pixel camera (or struck through), and the state as text. `fullscreen`: four corners
	 * pointing out (to go fullscreen) or in (to leave it), with what a click does as text. Switching on lets the
	 * waves run out once, switching off shakes the cross; nothing turns, `prefers-reduced-motion`
	 * keeps everything still.
	 */
	let { kind, on, onclick }: { kind: 'sound' | 'camera' | 'fullscreen'; on: boolean; onclick: () => void } = $props();

	const rects = (list: number[][]) => list.map(([x, y, w, h]) => `M${x} ${y}h${w}v${h}h${-w}z`).join('');

	// 8 × 8 grid, like PixelIcon
	const SPEAKER = rects([[0, 3, 2, 2], [2, 2, 1, 4], [3, 1, 1, 6]]);
	const WAVE_NEAR = rects([[5, 3, 1, 2]]);
	const WAVE_FAR = rects([[6, 1, 1, 1], [7, 2, 1, 4], [6, 6, 1, 1]]);
	const CROSS = rects([[5, 2, 1, 1], [7, 2, 1, 1], [6, 3, 1, 1], [5, 4, 1, 1], [7, 4, 1, 1]]);
	const CAMERA = rects([[1, 1, 2, 1], [0, 2, 6, 5], [6, 3, 1, 3], [7, 2, 1, 5]]);
	const LENS = rects([[2, 3, 2, 3]]);
	const EXPAND = rects([[0, 0, 3, 1], [0, 1, 1, 2], [5, 0, 3, 1], [7, 1, 1, 2], [0, 7, 3, 1], [0, 5, 1, 2], [5, 7, 3, 1], [7, 5, 1, 2]]);
	const SHRINK = rects([[2, 0, 1, 3], [0, 2, 2, 1], [5, 0, 1, 3], [6, 2, 2, 1], [2, 5, 1, 3], [0, 5, 2, 1], [5, 5, 1, 3], [6, 5, 2, 1]]);
	const SLASH = rects([[0, 0, 1, 1], [1, 1, 1, 1], [2, 2, 1, 1], [3, 3, 1, 1], [4, 4, 1, 1], [5, 5, 1, 1], [6, 6, 1, 1], [7, 7, 1, 1]]);

	const label = $derived(
		kind === 'fullscreen'
			? on
				? tr('Vollbild aus', 'Exit fullscreen')
				: tr('Vollbild', 'Fullscreen')
			: kind === 'sound' ? (on ? tr('Ton an', 'Sound on') : tr('Ton aus', 'Sound off')) : on ? tr('Kamera an', 'Camera on') : tr('Kamera aus', 'Camera off')
	);
	/** a new key after every switch: the animation plays again */
	let flips = $state(0);
</script>

<button
	type="button"
	class="toggle"
	class:off={!on && kind !== 'fullscreen'}
	aria-pressed={on}
	title={kind === 'fullscreen'
		? on
			? tr('Vollbild beenden (Esc)', 'Leave fullscreen (Esc)')
			: tr('Brett im Vollbild zeigen', 'Show the board fullscreen')
		: kind === 'sound'
		? on
			? tr('Ton ausschalten', 'Turn sound off')
			: tr('Ton einschalten', 'Turn sound on')
		: on
			? tr('Kamera ausschalten', 'Turn camera off')
			: tr('Kamera einschalten', 'Turn camera on')}
	onclick={() => {
		flips++;
		onclick();
	}}
>
	{#key flips}
		<svg class="icon" class:animate={flips > 0} viewBox="0 0 8 8" width="24" height="24" shape-rendering="crispEdges" aria-hidden="true">
			{#if kind === 'fullscreen'}
				<path fill="currentColor" d={on ? SHRINK : EXPAND} />
			{:else if kind === 'sound'}
				<path fill="currentColor" d={SPEAKER} />
				{#if on}
					<path class="wave near" fill="currentColor" d={WAVE_NEAR} />
					<path class="wave far" fill="currentColor" d={WAVE_FAR} />
				{:else}
					<path class="cross" d={CROSS} />
				{/if}
			{:else}
				<path fill="currentColor" fill-rule="evenodd" d={CAMERA + LENS} />
				{#if on}
					<path class="rec" d={rects([[1, 3, 1, 1]])} />
				{:else}
					<path class="cross slash" d={SLASH} />
				{/if}
			{/if}
		</svg>
	{/key}
	<span class="text">{label}</span>
</button>

<style>
	.toggle {
		display: inline-flex;
		align-items: center;
		gap: 8px;
		align-self: stretch;
		padding: 6px 12px 6px 10px;
		border: 0;
		background: var(--white);
		color: var(--ink);
		box-shadow: var(--outline-thin);
		margin: 2px;
		font-size: 0.8rem;
		font-weight: 800;
		text-transform: uppercase;
		cursor: pointer;
		transition: translate var(--fast) var(--ease);
	}

	@media (hover: hover) {
		.toggle:hover {
			translate: 0 -2px;
		}
	}

	.toggle:focus-visible {
		outline: 3px solid var(--focus);
		outline-offset: 2px;
	}

	.toggle.off {
		color: var(--ink-soft);
	}

	.icon {
		flex: none;
	}

	.cross {
		fill: var(--redstone);
	}

	/* the camera's recording light */
	.rec {
		fill: var(--redstone);
	}

	/* switched on: the waves run out from the speaker, twice */
	.animate .wave {
		animation: wave 900ms steps(1) both;
	}

	.animate .far {
		animation-delay: 120ms;
	}

	@keyframes wave {
		0%,
		50% {
			opacity: 0;
		}
		25%,
		75%,
		100% {
			opacity: 1;
		}
	}

	/* switched off: the cross shakes on whole pixels */
	.animate.icon:has(.cross) {
		animation: shake 360ms steps(1) both;
	}

	@keyframes shake {
		0%,
		100% {
			translate: 0 0;
		}
		20%,
		60% {
			translate: -3px 0;
		}
		40%,
		80% {
			translate: 3px 0;
		}
	}

	.animate .rec {
		animation: wave 900ms steps(1) both;
	}

	@media (prefers-reduced-motion: reduce) {
		.toggle,
		.animate .wave,
		.animate .rec,
		.animate.icon:has(.cross) {
			animation: none;
			transition: none;
		}
	}
</style>
