<script lang="ts">
	import { tr } from '$lib/i18n';
	import { arrowShape, colorOf, moveFor, pieceLabel, squareIndex, squareName, targetsBySquare, type Board } from './board';
	import Piece from './Piece.svelte';
	import type { Color } from './types';

	/**
	 * The chessboard. Moves are made by clicking a piece and then its target, by dragging, or with
	 * the keyboard (arrow keys move between squares, Enter or Space picks up and puts down). Only
	 * the moves in `legal` (from the server) can be made; a pawn reaching the last rank asks for
	 * its new piece first.
	 *
	 * Notes as on the big chess sites: a right click marks a square, a right drag draws an arrow
	 * (doing it again takes it away); Shift, Ctrl and Alt give other colours. A left click or the
	 * next position wipes them.
	 */
	let {
		board,
		orientation = 'white',
		legal = [],
		lastMove = null,
		check = null,
		size = $bindable(0),
		guides = [],
		badge = null,
		onmove
	}: {
		board: Board;
		orientation?: Color;
		/** legal moves in UCI; empty: nothing to move (not your turn, or browsing old moves) */
		legal?: string[];
		lastMove?: [number, number] | null;
		/** square of a king in check */
		check?: number | null;
		/** the board's width in px, as it snapped (for things that line up with it) */
		size?: number;
		/** arrows from outside (the engine's best move in the review), under the player's own */
		guides?: { from: number; to: number }[];
		/** a sign on a square (the grade of the last move in the review), `tone` its colour */
		badge?: { sq: number; sign: string; tone: string; label: string } | null;
		onmove?: (uci: string) => void;
	} = $props();

	let width = $state(0);
	// whole pixels per square, so the lines between them stay sharp
	const sq = $derived(Math.floor(width / 8));
	$effect(() => {
		size = sq * 8;
	});
	const order = $derived.by(() => {
		const rows = [7, 6, 5, 4, 3, 2, 1, 0].map((rank) => [0, 1, 2, 3, 4, 5, 6, 7].map((file) => rank * 8 + file));
		const flat = rows.flat();
		return orientation === 'white' ? flat : flat.reverse();
	});
	const targets = $derived(targetsBySquare(legal));
	const mover = $derived<Color | null>(legal.length ? colorOf(board[squareIndex(legal[0])]) : null);

	let selected = $state<number | null>(null);
	let promotion = $state<{ from: number; to: number } | null>(null);
	// `again`: the piece was already picked up, so a plain click puts it back
	let drag = $state<{ from: number; x: number; y: number; sx: number; sy: number; moved: boolean; again: boolean } | null>(null);
	let focused = $state(12);
	let grid = $state<HTMLDivElement>();

	type Note = 'main' | 'green' | 'blue' | 'yellow';
	let marks = $state<Record<number, Note>>({});
	let arrows = $state<{ from: number; to: number; note: Note }[]>([]);
	/** a right drag on its way: from where, over which square now */
	let sketch = $state<{ from: number; to: number; note: Note } | null>(null);
	const shown = $derived(sketch && sketch.to !== sketch.from ? [...arrows, sketch] : arrows);

	const noteOf = (event: PointerEvent): Note =>
		event.shiftKey ? 'green' : event.ctrlKey || event.metaKey ? 'blue' : event.altKey ? 'yellow' : 'main';

	function clearNotes() {
		if (Object.keys(marks).length) marks = {};
		if (arrows.length) arrows = [];
	}

	// a new position wipes the notes; keyed by the position itself, not the array, since the
	// online game hands over a fresh array with every server message (draw offers, reconnects, …)
	const position = $derived(board.join(','));
	$effect(() => {
		void position;
		marks = {};
		arrows = [];
		sketch = null;
	});

	function finishNote(to: number | null) {
		if (!sketch) return;
		const { from, note } = sketch;
		sketch = null;
		if (to === null) return;
		if (to === from) {
			if (marks[from] === note) {
				const rest = { ...marks };
				delete rest[from];
				marks = rest;
			} else {
				marks = { ...marks, [from]: note };
			}
			return;
		}
		const k = arrows.findIndex((a) => a.from === from && a.to === to);
		const same = k >= 0 && arrows[k].note === note;
		arrows = [...arrows.filter((_, j) => j !== k), ...(same ? [] : [{ from, to, note }])];
	}

	// a new position (or no more moves): whatever was picked up is put back
	$effect(() => {
		void legal;
		selected = null;
		promotion = null;
		drag = null;
	});

	function play(from: number, to: number) {
		const move = moveFor(legal, from, to);
		if (move === 'promote') {
			promotion = { from, to };
		} else if (move) {
			selected = null;
			onmove?.(move);
		}
	}

	function promote(type: string) {
		if (!promotion) return;
		const { from, to } = promotion;
		promotion = null;
		selected = null;
		onmove?.(squareName(from) + squareName(to) + type);
	}

	/** A click (pointer or keyboard) on a square. */
	function choose(i: number) {
		if (promotion) return;
		if (selected !== null && targets.get(selected)?.has(i)) play(selected, i);
		else if (targets.has(i) && selected !== i) selected = i;
		else selected = null;
	}

	function squareAt(x: number, y: number): number | null {
		const el = document.elementFromPoint(x, y)?.closest<HTMLElement>('[data-sq]');
		return el && grid?.contains(el) ? Number(el.dataset.sq) : null;
	}

	function onpointerdown(event: PointerEvent, i: number) {
		if (event.button === 2 && !drag) {
			event.preventDefault();
			sketch = { from: i, to: i, note: noteOf(event) };
			(event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
			return;
		}
		if (event.button !== 0 || promotion) return;
		clearNotes();
		if (selected !== null && targets.get(selected)?.has(i)) {
			event.preventDefault();
			play(selected, i);
			return;
		}
		if (!targets.has(i)) {
			selected = null;
			return;
		}
		event.preventDefault();
		drag = { from: i, x: event.clientX, y: event.clientY, sx: event.clientX, sy: event.clientY, moved: false, again: selected === i };
		selected = i;
		(event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
		(event.currentTarget as HTMLElement).focus({ preventScroll: true });
		focused = i;
	}

	function onpointermove(event: PointerEvent) {
		if (sketch) {
			const over = squareAt(event.clientX, event.clientY);
			if (over !== null) sketch.to = over;
		}
		if (!drag) return;
		drag.x = event.clientX;
		drag.y = event.clientY;
		if (Math.hypot(drag.x - drag.sx, drag.y - drag.sy) > 4) drag.moved = true;
	}

	function onpointerup(event: PointerEvent) {
		if (sketch && event.button === 2) {
			finishNote(squareAt(event.clientX, event.clientY));
			return;
		}
		if (!drag) return;
		const { from, moved, again } = drag;
		drag = null;
		if (!moved) {
			if (again) selected = null; // a click: picked up, or put back on the second click
			return;
		}
		const to = squareAt(event.clientX, event.clientY);
		if (to !== null && targets.get(from)?.has(to)) play(from, to);
		else if (to !== from) selected = null;
	}

	function onkeydown(event: KeyboardEvent, i: number) {
		const step = orientation === 'white' ? 1 : -1;
		const file = i % 8;
		const rank = Math.floor(i / 8);
		const moves: Record<string, [number, number]> = {
			ArrowLeft: [-step, 0],
			ArrowRight: [step, 0],
			ArrowUp: [0, step],
			ArrowDown: [0, -step]
		};
		if (event.key in moves) {
			event.preventDefault();
			const [df, dr] = moves[event.key];
			const f = Math.min(7, Math.max(0, file + df));
			const r = Math.min(7, Math.max(0, rank + dr));
			focused = r * 8 + f;
			grid?.querySelector<HTMLElement>(`[data-sq="${focused}"]`)?.focus();
		} else if (event.key === 'Escape') {
			selected = null;
			promotion = null;
			clearNotes();
		}
	}

	function label(i: number): string {
		const piece = board[i];
		const parts = [squareName(i)];
		if (piece) parts.push(pieceLabel(piece));
		if (selected !== null && targets.get(selected)?.has(i)) parts.push(piece ? tr('schlagen', 'capture') : tr('hierhin ziehen', 'move here'));
		else if (selected === i) parts.push(tr('ausgewählt', 'selected'));
		return parts.join(', ');
	}

	const PROMOTIONS = $derived([
		['q', tr('Dame', 'Queen')],
		['r', tr('Turm', 'Rook')],
		['b', tr('Läufer', 'Bishop')],
		['n', tr('Springer', 'Knight')]
	]);
</script>

<div class="frame" bind:clientWidth={width}>
	<div
		class="board"
		role="grid"
		aria-label={tr('Schachbrett', 'Chessboard')}
		tabindex="-1"
		bind:this={grid}
		style:--sq="{sq}px"
		style:visibility={sq ? 'visible' : 'hidden'}
		{onpointermove}
		{onpointerup}
		onpointercancel={() => {
			drag = null;
			sketch = null;
		}}
		oncontextmenu={(e) => e.preventDefault()}
	>
		{#each order as i, n (i)}
			{@const piece = board[i]}
			{@const file = i % 8}
			{@const rank = Math.floor(i / 8)}
			{@const target = selected !== null && targets.get(selected)?.has(i)}
			<button
				class="square"
				class:light={(file + rank) % 2 === 1}
				class:last={lastMove && (lastMove[0] === i || lastMove[1] === i)}
				class:selected={selected === i}
				class:movable={targets.has(i)}
				class:check={check === i}
				data-sq={i}
				role="gridcell"
				tabindex={focused === i ? 0 : -1}
				aria-label={label(i)}
				onpointerdown={(e) => onpointerdown(e, i)}
				onclick={(e) => e.detail === 0 && choose(i)}
				onkeydown={(e) => onkeydown(e, i)}
				onfocus={() => (focused = i)}
			>
				{#if marks[i]}<span class="mark {marks[i]}"></span>{/if}
				{#if n % 8 === 0}<span class="coord rank">{rank + 1}</span>{/if}
				{#if n >= 56}<span class="coord file">{'abcdefgh'[file]}</span>{/if}
				{#if piece}
					<span class="piece" class:lifted={drag?.from === i && drag.moved}><Piece {piece} /></span>
				{/if}
				{#if target}<span class="hint" class:capture={!!piece}></span>{/if}
				{#if badge?.sq === i}<span class="badge" style:--grade={badge.tone} title={badge.label}>{badge.sign}</span>{/if}
			</button>
		{/each}

		{#if shown.length || guides.length}
			<svg class="notes" viewBox="0 0 8 8" aria-hidden="true">
				{#each guides as arrow, k (k)}
					{@const shape = arrowShape(arrow.from, arrow.to, orientation)}
					<g class="arrow guide">
						<polyline points={shape.line.join(' ')} />
						<polygon points={shape.head.join(' ')} />
					</g>
				{/each}
				{#each shown as arrow, k (k)}
					{@const shape = arrowShape(arrow.from, arrow.to, orientation)}
					<g class="arrow {arrow.note}">
						<polyline points={shape.line.join(' ')} />
						<polygon points={shape.head.join(' ')} />
					</g>
				{/each}
			</svg>
		{/if}

		{#if promotion && mover}
			<div class="promotion" role="dialog" aria-label={tr('Umwandlung: wähle die neue Figur', 'Promotion: pick the new piece')}>
				{#each PROMOTIONS as [type, name] (type)}
					<button class="promo" onclick={() => promote(type)} aria-label={name}>
						<Piece piece={mover === 'white' ? type.toUpperCase() : type} />
					</button>
				{/each}
				<button class="cancel" onclick={() => (promotion = null)}>{tr('Abbrechen', 'Cancel')}</button>
			</div>
		{/if}
	</div>

	{#if drag?.moved && board[drag.from]}
		<span class="floating" style:left="{drag.x - sq / 2}px" style:top="{drag.y - sq / 2}px" style:width="{sq}px" style:height="{sq}px">
			<Piece piece={board[drag.from]} />
		</span>
	{/if}
</div>

<style>
	.frame {
		width: 100%;
	}

	.board {
		--light: #efe3c2;
		--dark: #6f9b50;
		position: relative;
		display: grid;
		grid-template-columns: repeat(8, var(--sq));
		grid-auto-rows: var(--sq);
		width: max-content;
		margin-inline: auto;
		box-shadow:
			0 0 0 var(--px) var(--line),
			var(--px) var(--px) 0 var(--px) var(--hard);
		/* dragging must not scroll the page */
		touch-action: none;
		user-select: none;
		-webkit-user-select: none;
	}

	:global(:root[data-theme='dark']) .board {
		--light: #c9b991;
		--dark: #4c7639;
	}

	@media (prefers-color-scheme: dark) {
		:global(:root:not([data-theme='light'])) .board {
			--light: #c9b991;
			--dark: #4c7639;
		}
	}

	.square {
		position: relative;
		display: grid;
		place-items: center;
		width: var(--sq);
		height: var(--sq);
		padding: 0;
		border: 0;
		background: var(--dark);
		color: var(--light);
		cursor: default;
	}

	.square.light {
		background: var(--light);
		color: var(--dark);
	}

	.square.movable {
		cursor: grab;
	}

	/* last move and selection as tints over the square colour */
	.square.last::before,
	.square.selected::before {
		content: '';
		position: absolute;
		inset: 0;
		background: color-mix(in srgb, var(--gold) 55%, transparent);
	}

	.square.selected::before {
		background: color-mix(in srgb, var(--diamond) 60%, transparent);
	}

	.square.check {
		background: radial-gradient(circle, var(--redstone) 0 35%, color-mix(in srgb, var(--redstone) 50%, var(--dark)) 75%);
	}

	.square:focus-visible {
		outline: 3px solid var(--focus);
		outline-offset: -3px;
		z-index: 2;
	}

	/* notes: red (or green, blue, yellow) squares and orange arrows over the pieces */
	.mark {
		position: absolute;
		inset: 0;
		background: rgb(235 97 80 / 0.8);
		pointer-events: none;
	}

	.mark.green {
		background: rgb(172 206 89 / 0.85);
	}

	.mark.blue {
		background: rgb(82 176 220 / 0.85);
	}

	.mark.yellow {
		background: rgb(246 200 76 / 0.85);
	}

	.notes {
		position: absolute;
		inset: 0;
		z-index: 4;
		width: 100%;
		height: 100%;
		pointer-events: none;
	}

	.arrow {
		color: #ffaa00;
		opacity: 0.8;
	}

	.arrow.guide {
		color: #5fa83a;
	}

	/* the grade of a move, as a round sign in the square's top right corner */
	.badge {
		position: absolute;
		top: -6%;
		right: -6%;
		z-index: 5;
		display: grid;
		place-items: center;
		width: 38%;
		height: 38%;
		border-radius: 50%;
		background: var(--grade, #5fa83a);
		box-shadow: 0 1px 0 2px rgb(0 0 0 / 0.25);
		color: #fff;
		font-size: max(9px, calc(var(--sq) * 0.19));
		font-weight: 900;
		line-height: 1;
		pointer-events: none;
	}

	.arrow.green {
		color: #9fcf3f;
	}

	.arrow.blue {
		color: #48c1f9;
	}

	.arrow.yellow {
		color: #f8e04c;
	}

	.arrow polyline {
		fill: none;
		stroke: currentColor;
		stroke-width: 0.18;
		stroke-linejoin: miter;
	}

	.arrow polygon {
		fill: currentColor;
	}

	.piece {
		position: relative;
		z-index: 1;
		width: 100%;
		height: 100%;
		pointer-events: none;
	}

	.piece.lifted {
		opacity: 0.3;
	}

	.floating {
		position: fixed;
		z-index: 50;
		pointer-events: none;
		filter: drop-shadow(3px 3px 0 rgb(0 0 0 / 0.25));
	}

	/* where the picked-up piece may go: a square dot, or corners on a capture */
	.hint {
		position: absolute;
		z-index: 2;
		width: 28%;
		height: 28%;
		background: color-mix(in srgb, var(--ender) 45%, transparent);
		pointer-events: none;
	}

	.hint.capture {
		inset: 0;
		width: auto;
		height: auto;
		background:
			linear-gradient(135deg, var(--hint-c) 0 18%, transparent 18%) top left,
			linear-gradient(225deg, var(--hint-c) 0 18%, transparent 18%) top right,
			linear-gradient(45deg, var(--hint-c) 0 18%, transparent 18%) bottom left,
			linear-gradient(315deg, var(--hint-c) 0 18%, transparent 18%) bottom right;
		background-repeat: no-repeat;
		background-size: 50% 50%;
		--hint-c: color-mix(in srgb, var(--ender) 55%, transparent);
	}

	.coord {
		position: absolute;
		z-index: 3;
		font-size: max(9px, calc(var(--sq) * 0.2));
		padding: 0 2px;
		background: color-mix(in srgb, var(--light) 82%, transparent);
		color: #24401a;
		font-weight: 800;
		line-height: 1;
		pointer-events: none;
	}

	.rank {
		top: 3px;
		left: 3px;
	}

	.file {
		right: 3px;
		bottom: 3px;
	}

	.promotion {
		position: absolute;
		inset: 0;
		z-index: 10;
		display: flex;
		flex-wrap: wrap;
		align-content: center;
		justify-content: center;
		gap: 8px;
		padding: 12px;
		background: color-mix(in srgb, var(--paper) 82%, transparent);
	}

	.promo {
		width: calc(var(--sq) * 1.4);
		height: calc(var(--sq) * 1.4);
		padding: 6px;
		border: 0;
		background: var(--white);
		box-shadow: var(--outline-thin);
		cursor: pointer;
	}

	.promo:hover,
	.promo:focus-visible {
		background: var(--gold);
		translate: 0 -2px;
	}

	.cancel {
		flex-basis: 100%;
		max-width: max-content;
		padding: 6px 12px;
		border: 0;
		background: transparent;
		color: var(--ink);
		font-weight: 800;
		text-decoration: underline 2px;
		cursor: pointer;
	}

	@media (prefers-reduced-motion: reduce) {
		.promo:hover {
			translate: none;
		}
	}
</style>
