<script lang="ts" module>
	const NONE = new Set<number>();
</script>

<script lang="ts">
	import { tr } from '$lib/i18n';
	import { box, col, row, sym } from './logic';

	/**
	 * The board, 9 × 9 or the Malte mode's 16 × 16 (by the length of the grid). Highlights the selected cell, its row, column and box, and every cell with
	 * the same digit, also as a note; rule conflicts and cells the check found wrong are marked
	 * (not by colour only).
	 */
	let {
		givens,
		entries,
		notes,
		selected,
		conflicts,
		wrong,
		solution = null,
		disabled = false,
		area = NONE,
		marked = NONE,
		struck = null,
		target = null,
		onselect
	}: {
		givens: string;
		entries: string;
		notes: number[];
		selected: number | null;
		conflicts: Set<number>;
		wrong: Set<number>;
		solution?: string | null;
		disabled?: boolean;
		/** training hints: the rows, columns and boxes a hint is about (soft wash) */
		area?: Set<number>;
		/** training hints: the cells of the pattern (outlined) */
		marked?: Set<number>;
		/** training hints: candidates the hint rules out, per cell a mask (shown struck through) */
		struck?: Map<number, number> | null;
		/** training hints: the cell the hint fills */
		target?: number | null;
		onselect: (i: number) => void;
	} = $props();

	const n = $derived(Math.round(Math.sqrt(givens.length)));
	const b = $derived(Math.round(Math.sqrt(n)));
	const DIGITS = $derived(Array.from({ length: n }, (_, k) => k + 1));
	const digit = $derived(selected !== null && entries[selected] !== '0' ? entries[selected] : null);

	function related(i: number) {
		if (selected === null || i === selected) return false;
		return row(i, n) === row(selected, n) || col(i, n) === col(selected, n) || box(i, n) === box(selected, n);
	}

	function label(i: number) {
		const value = entries[i];
		const where = tr(`Zeile ${row(i, n) + 1}, Spalte ${col(i, n) + 1}`, `Row ${row(i, n) + 1}, column ${col(i, n) + 1}`);
		if (givens[i] !== '0') return `${where}: ${value}, ${tr('vorgegeben', 'given')}`;
		if (value === '0') {
			const marks = DIGITS.filter((d) => notes[i] & (1 << (d - 1))).map(sym);
			return marks.length
				? `${where}: ${tr('leer, Notizen', 'empty, notes')} ${marks.join(' ')}`
				: `${where}: ${tr('leer', 'empty')}`;
		}
		const problems = [conflicts.has(i) && tr('Konflikt', 'conflict'), wrong.has(i) && tr('falsch', 'wrong')].filter(Boolean).join(', ');
		return `${where}: ${value}${problems ? `, ${problems}` : ''}`;
	}
</script>

<div class="board" class:big={n > 9} role="grid" aria-label={n > 9 ? 'Sudoku 16 × 16' : 'Sudoku'} style:--n={n} style:--b={b}>
	{#each { length: n }, r (r)}
		<div class="line" role="row">
			{#each { length: n }, c (c)}
				{@const i = r * n + c}
				{@const value = entries[i]}
				{@const given = givens[i] !== '0'}
				<button
					role="gridcell"
					class="cell"
					class:given
					class:selected={i === selected}
					class:related={related(i)}
					class:same={digit !== null && value === digit && i !== selected}
					class:conflict={conflicts.has(i)}
					class:wrong={wrong.has(i)}
					class:revealed={!!solution && value === '0'}
					class:area={area.has(i)}
					class:marked={marked.has(i)}
					class:target={i === target}
					class:right-edge={(c + 1) % b === 0 && c < n - 1}
					class:bottom-edge={(r + 1) % b === 0 && r < n - 1}
					aria-label={label(i)}
					aria-selected={i === selected}
					tabindex={i === (selected ?? 0) ? 0 : -1}
					data-cell={i}
					{disabled}
					onclick={() => onselect(i)}
				>
					{#if value !== '0'}
						<span class="digit">{value}</span>
					{:else if solution}
						<span class="digit">{solution[i]}</span>
					{:else if notes[i] || struck?.get(i)}
						{@const out = struck?.get(i) ?? 0}
						<span class="notes" aria-hidden="true">
							{#each DIGITS as d (d)}
								{@const noted = (notes[i] & (1 << (d - 1))) !== 0}
								{@const gone = (out & (1 << (d - 1))) !== 0}
								<span class:same={noted && sym(d) === digit} class:gone>{noted || gone ? sym(d) : ''}</span>
							{/each}
						</span>
					{/if}
				</button>
			{/each}
		</div>
	{/each}
</div>

<style>
	/* digits the player entered: blue, lighter on the dark theme's dark cells */
	.board {
		--entry: var(--lapis);
		--cell-line: color-mix(in srgb, var(--ink) 22%, var(--white));
		--box-line: var(--ink);
	}

	@media (prefers-color-scheme: dark) {
		:global(:root:not([data-theme='light'])) .board {
			--entry: var(--sky);
		}
	}

	:global(:root[data-theme='dark']) .board {
		--entry: var(--sky);
	}

	.board {
		/* the board takes what the screen height leaves, but never gets tiny; the same overall size
		   for 9 × 9 and 16 × 16 (30–62px cells, or 17–35px) */
		--cell: clamp(
			calc(270px / var(--n, 9)),
			min(calc(var(--room, 600px) / (var(--n, 9) + 0.6)), calc((100vw - 2 * var(--gutter) - 24px) / var(--n, 9))),
			calc(558px / var(--n, 9))
		);
		display: grid;
		width: fit-content;
		padding: 4px;
		background: var(--box-line);
		box-shadow: var(--drop);
	}

	.line {
		display: flex;
	}

	.cell {
		position: relative;
		display: grid;
		place-items: center;
		width: var(--cell);
		height: var(--cell);
		padding: 0;
		border: 0;
		/* cell lines and box lines follow the theme: dark on light cells, light on dark ones */
		border-right: 2px solid var(--cell-line);
		border-bottom: 2px solid var(--cell-line);
		background: var(--white);
		color: var(--ink);
		cursor: pointer;
		-webkit-tap-highlight-color: transparent;
	}

	/* the 3 × 3 boxes */
	.cell.right-edge {
		border-right: 4px solid var(--box-line);
	}

	.cell.bottom-edge {
		border-bottom: 4px solid var(--box-line);
	}

	.line:last-child .cell {
		border-bottom: 0;
	}

	.cell:last-child {
		border-right: 0;
	}

	.cell:focus-visible {
		outline: 3px solid var(--lapis);
		outline-offset: -3px;
		z-index: 1;
	}

	.cell.related {
		background: color-mix(in srgb, var(--sky) 22%, var(--white));
	}

	.cell.same {
		background: color-mix(in srgb, var(--sky) 55%, var(--white));
	}

	.cell.selected {
		background: var(--sky);
		color: var(--on-tone);
	}

	.digit {
		font-family: var(--font-display);
		font-size: var(--pix-3);
		line-height: 28px;
		color: var(--entry);
	}

	.given .digit {
		color: var(--ink);
	}

	.selected .digit {
		color: var(--on-tone);
	}

	@media (max-height: 760px), (max-width: 420px) {
		.digit {
			font-size: var(--pix-2);
			line-height: 1;
		}
	}

	/* 16 × 16: smaller cells, the smaller pixel size, thinner lines */
	.big .digit {
		font-size: var(--pix-2);
		line-height: 1;
	}

	.big .cell {
		border-right-width: 1px;
		border-bottom-width: 1px;
	}

	.big .cell.right-edge {
		border-right-width: 3px;
	}

	.big .cell.bottom-edge {
		border-bottom-width: 3px;
	}

	.big .cell.conflict .digit,
	.big .cell.wrong .digit {
		text-decoration-thickness: 2px;
		text-underline-offset: 2px;
	}

	/* problems: red tint and an underline, so they don't depend on colour alone */
	.cell.conflict .digit,
	.cell.wrong .digit {
		color: var(--redstone);
		text-decoration: underline 3px;
		text-underline-offset: 4px;
	}

	.cell.wrong {
		background: color-mix(in srgb, var(--redstone) 25%, var(--white));
	}

	.cell.revealed .digit {
		color: var(--ink-soft);
	}

	.notes {
		display: grid;
		grid-template-columns: repeat(var(--b, 3), 1fr);
		width: 100%;
		height: 100%;
		padding: 2px;
		font-size: clamp(6px, calc(var(--cell) / (var(--b, 3) + 1.4)), 13px);
		font-weight: 700;
		line-height: 1;
		color: var(--ink-soft);
	}

	.notes span {
		display: grid;
		place-items: center;
	}

	/* a note matching the selected digit gets the same tint as cells holding it */
	.notes .same {
		background: color-mix(in srgb, var(--sky) 55%, var(--white));
		color: var(--ink);
	}

	.cell:disabled {
		cursor: default;
	}

	/* training hints: the area washed in gold, the pattern outlined, ruled-out candidates struck
	   through in red, the cell to fill outlined thicker (outlines and strokes, not colour alone) */
	.cell.area {
		background: color-mix(in srgb, var(--gold) 22%, var(--white));
	}

	.cell.marked {
		background: color-mix(in srgb, var(--gold) 50%, var(--white));
		box-shadow: inset 0 0 0 2px var(--ink);
	}

	.cell.target {
		background: color-mix(in srgb, var(--emerald) 50%, var(--white));
		box-shadow: inset 0 0 0 4px var(--ink);
	}

	.notes .gone {
		color: var(--redstone);
		text-decoration: line-through 2px;
	}
</style>
