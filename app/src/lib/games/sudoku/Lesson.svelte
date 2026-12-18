<script lang="ts">
	import { tr } from '$lib/i18n';
	import Board from './Board.svelte';
	import { lesson } from './lessons';
	import type { PracticeTechnique } from './practice';

	/**
	 * A technique's tutorial, played on the game's board like a replay: one frame at a time (the
	 * position, where to look, the pattern, what follows, the result), by hand or on its own, each
	 * frame as long as its text needs.
	 */
	let { technique, onpractise }: { technique: PracticeTechnique; onpractise: (t: PracticeTechnique) => void } = $props();

	const NONE = new Set<number>();
	const frames = $derived(lesson(technique, tr));
	let index = $state(0);
	let playing = $state(false);
	const frame = $derived(frames[Math.min(index, frames.length - 1)]);

	// another technique starts from its first frame
	$effect(() => {
		void technique;
		index = 0;
		playing = false;
	});

	// playing: the next frame once this one's text is read; stops at the end
	$effect(() => {
		if (!playing) return;
		if (index >= frames.length - 1) {
			playing = false;
			return;
		}
		const id = setTimeout(() => index++, 2400 + frame.caption.length * 40);
		return () => clearTimeout(id);
	});

	function go(to: number) {
		index = Math.max(0, Math.min(frames.length - 1, to));
		playing = false;
	}

	function toggle() {
		if (!playing && index >= frames.length - 1) index = 0;
		playing = !playing;
	}
</script>

<div class="lesson">
	<div class="stage">
		<Board
			givens={frames[0].entries}
			entries={frame.entries}
			notes={frame.notes}
			selected={null}
			conflicts={NONE}
			wrong={NONE}
			disabled
			area={frame.area}
			marked={frame.marked}
			struck={frame.struck}
			target={frame.target}
			onselect={() => {}}
		/>
	</div>

	<div class="side">
		<div class="say">
			<p class="eyebrow">{frame.title} <span class="num">· {index + 1}/{frames.length}</span></p>
			<p class="caption" aria-live="polite">{frame.caption}</p>
		</div>

		<div class="steps" role="group" aria-label={tr('Schritte', 'Steps')}>
			{#each frames as f, i (i)}
				<button class="dot" class:seen={i < index} aria-current={i === index ? 'step' : undefined} aria-label={`${i + 1}: ${f.title}`} title={f.title} onclick={() => go(i)}></button>
			{/each}
		</div>

		<div class="transport">
			<button class="btn small" onclick={() => go(0)} aria-label={tr('Von vorn', 'Restart')} title={tr('Von vorn', 'Restart')}>⏮</button>
			<button class="btn small" disabled={index === 0} onclick={() => go(index - 1)} aria-label={tr('Ein Schritt zurück', 'One step back')} title={tr('Ein Schritt zurück', 'One step back')}>◀</button>
			<button class="btn small play" data-tone="sky" onclick={toggle} aria-label={playing ? 'Pause' : tr('Abspielen', 'Play')}>{playing ? '❚❚' : '▶'}</button>
			<button class="btn small" disabled={index === frames.length - 1} onclick={() => go(index + 1)} aria-label={tr('Ein Schritt vor', 'One step ahead')} title={tr('Ein Schritt vor', 'One step ahead')}>▶|</button>
		</div>

		<button class="btn small" data-tone="gold" onclick={() => onpractise(technique)}>{tr('Selbst üben', 'Practise it')}</button>
	</div>
</div>

<style>
	.lesson {
		/* the board sizes itself from --room (Board.svelte) */
		--room: min(430px, calc((100vw - 2 * var(--gutter) - 24px) * 9.6 / 9));
		display: grid;
		grid-template-columns: auto minmax(0, 1fr);
		gap: 24px;
		align-items: start;
	}

	.side {
		display: grid;
		gap: 14px;
		justify-items: start;
	}

	.say {
		display: grid;
		gap: 8px;
		width: 100%;
		min-height: 170px;
		align-content: start;
	}

	.say .eyebrow {
		margin: 0;
	}

	.num {
		opacity: 0.7;
	}

	.caption {
		margin: 0;
		font-weight: 600;
		line-height: 1.5;
	}

	.steps {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
	}

	/* one pixel square per frame: filled once seen, outlined thick for the current one */
	.dot {
		width: 18px;
		height: 18px;
		padding: 0;
		border: 0;
		background: var(--paper-2);
		box-shadow: inset 0 0 0 2px currentColor;
		color: inherit;
		cursor: pointer;
	}

	.dot.seen {
		background: var(--sky);
	}

	.dot[aria-current='step'] {
		background: var(--gold);
		box-shadow: inset 0 0 0 4px var(--ink);
	}

	.transport {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
	}

	.transport .btn {
		min-width: 48px;
		margin: 0;
	}

	@media (max-width: 899px) {
		.lesson {
			grid-template-columns: minmax(0, 1fr);
			justify-items: center;
		}

		.side {
			width: min(560px, 100%);
		}

		.say {
			min-height: 150px;
		}
	}
</style>
