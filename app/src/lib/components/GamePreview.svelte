<script lang="ts">
	import Piece from '$lib/games/chess/Piece.svelte';
	import Die from '$lib/games/pasch/Die.svelte';
	import Flag from '$lib/games/minesweeper/Flag.svelte';

	/**
	 * Static pixel picture of a game for its card and its page (decoration, no game logic). A little
	 * night screen; `themed` paints it in the colors of the page instead, like the real boards.
	 */
	let { id, large = false, themed = false }: { id: string; large?: boolean; themed?: boolean } = $props();

	// Snake: body cells from tail to head on a 12 × 7 board, and the apple
	const SNAKE = [[1, 5], [2, 5], [3, 5], [4, 5], [4, 4], [4, 3], [5, 3], [6, 3], [7, 3], [7, 2]];
	const APPLE = [9, 2];

	// Wordle: one guess with its colours, then the solution
	const GUESSES = [
		{ word: 'PLANE', marks: ['correct', 'present', 'absent', 'absent', 'present'] },
		{ word: 'PIXEL', marks: ['correct', 'correct', 'correct', 'correct', 'correct'] }
	];

	// Sudoku: a 4 × 4 mini board as its four 2 × 2 boxes, 0 = empty; one empty cell is selected
	const BOXES = [[1, 0, 0, 4], [0, 4, 1, 0], [0, 1, 4, 0], [4, 0, 0, 1]];
	const SELECTED = [1, 3];

	// Quiz: a board of values, two fields played, one open
	const QUIZ = [100, 200, 300];
	const PLAYED = [1, 6];
	const OPEN = 8;

	// Chess: the corner of a board after 1. e4 e5 2. Sf3 — a 4 × 4 cut, the last move marked
	const CHESS = ['', 'p', '', 'k', 'p', '', 'p', '', '', 'P', '', '', 'N', '', 'P', 'K'];
	const CHESS_LAST = [12];

	// Pixel-Pasch: four fives held, the last die still rolling for the Pixel-Pasch
	const DICE = [5, 5, 2, 5, 5];
	const DICE_HELD = [true, true, false, true, true];

	// Pixel-Ships: a corner of the sea, a sunk destroyer, a hit, two misses and a sighting
	const SEA_SIZE = 6;
	const SEA: Record<number, string> = { 7: 'wreck', 8: 'wreck', 15: 'miss', 21: 'hit', 27: 'seen', 32: 'miss' };

	// Stadt, Land, Fluss: the letter and three answers on their lines, the last one still open
	const SHEET = [['Stadt', 'Bonn'], ['Land', 'Belgien'], ['Fluss', '']];

	// Pixelsweeper: a whole 6 × 5 field with four mines, opened from the bottom left; every number
	// counts the mines around it and a 0 has no covered neighbour, like in the game. Two of the mines
	// are flagged. . covered, F flag
	const FIELD = ['...F..', '..212.', '.F101.', '11101.', '00001.'];

	// Puzzle: coloured regions on a 5 × 5 board, a few cells solved
	const REGIONS = 'aabbbaacbbdcccbddceedddee';
	const TONES: Record<string, string> = { a: 'pink', b: 'sky', c: 'gold', d: 'grass', e: 'amethyst' };
	const SOLVED = [1, 8, 15, 22];
</script>

<div class="preview" class:large class:themed aria-hidden="true">
	{#if id === 'snake'}
		<div class="board snake-board">
			{#each SNAKE as [x, y], i (i)}
				<span class="cell body" class:head={i === SNAKE.length - 1} style:--x={x} style:--y={y}></span>
			{/each}
			<span class="cell apple" style:--x={APPLE[0]} style:--y={APPLE[1]}></span>
		</div>
	{:else if id === 'wordle'}
		<div class="words">
			{#each GUESSES as guess, r (r)}
				<div class="word">
					{#each guess.word as letter, i (i)}
						<span class="tile {guess.marks[i]}" style:--i={r * 5 + i}>{letter}</span>
					{/each}
				</div>
			{/each}
		</div>
	{:else if id === 'sudoku'}
		<div class="sudoku">
			{#each BOXES as box, b (b)}
				<div class="block">
					{#each box as n, i (i)}
						<span class="sq" class:selected={b === SELECTED[0] && i === SELECTED[1]}>{n || ''}</span>
					{/each}
				</div>
			{/each}
		</div>
	{:else if id === 'pixel-quiz'}
		<div class="quiz">
			{#each { length: 12 }, i (i)}
				<span class="field" class:played={PLAYED.includes(i)} class:open={i === OPEN}>{PLAYED.includes(i) ? '' : QUIZ[Math.floor(i / 4)]}</span>
			{/each}
		</div>
	{:else if id === 'chess'}
		<div class="chess">
			{#each CHESS as piece, i (i)}
				<span class="csq" class:light={(i + Math.floor(i / 4)) % 2 === 0} class:last={CHESS_LAST.includes(i)}>
					{#if piece}<span class="cp"><Piece {piece} /></span>{/if}
				</span>
			{/each}
		</div>
	{:else if id === 'pixel-pasch'}
		<div class="dice">
			{#each DICE as value, i (i)}<Die {value} held={DICE_HELD[i]} index={i} small={!large} />{/each}
		</div>
	{:else if id === 'pixel-ships'}
		<div class="sea">
			{#each { length: SEA_SIZE * SEA_SIZE }, i (i)}
				<span class="wave {SEA[i] ?? ''}" class:alt={(i + Math.floor(i / SEA_SIZE)) % 2 === 1}></span>
			{/each}
		</div>
	{:else if id === 'pixelsweeper'}
		<div class="field-board">
			{#each FIELD.join('') as value, i (i)}
				<span class="mcell n{value}" class:covered={value === '.' || value === 'F'} class:alt={(i + Math.floor(i / 6)) % 2 === 1}>
					{#if value === 'F'}<Flag size={large ? 24 : 12} />{:else if value !== '.' && value !== '0'}{value}{/if}
				</span>
			{/each}
		</div>
	{:else if id === 'stadt-land-fluss'}
		<div class="sheet">
			<span class="sheet-letter">B</span>
			<div class="sheet-lines">
				{#each SHEET as [, answer], i (i)}
					<span class="sheet-line" class:open={!answer} style:--w="{answer.length || 3}"></span>
				{/each}
			</div>
		</div>
	{:else}
		<div class="regions">
			{#each REGIONS as region, i (i)}
				<span class="field" data-tone={TONES[region]} class:solved={SOLVED.includes(i)}></span>
			{/each}
		</div>
	{/if}
</div>

<style>
	/* a little game screen: dark, with a faint pixel grid */
	.preview {
		--cell: 12px;
		display: grid;
		place-items: center;
		height: 160px;
		background:
			linear-gradient(90deg, rgb(255 255 255 / 0.04) 2px, transparent 0) 0 0 / 12px 12px,
			linear-gradient(rgb(255 255 255 / 0.04) 2px, transparent 0) 0 0 / 12px 12px,
			var(--night);
		color: var(--night-fg);
		box-shadow: inset 0 0 0 var(--px) var(--line);
	}

	.preview.themed {
		--night: var(--white);
		--night-fg: var(--ink);
	}

	/* at least this high, and higher when a board needs it (Pixelsweeper's field on a phone) */
	.preview.large {
		--cell: 24px;
		height: auto;
		min-height: clamp(240px, 40vw, 320px);
		padding: 16px 0;
	}

	@media (max-width: 380px) {
		.preview.large {
			--cell: 20px;
		}
	}

	/* ----- snake ----- */
	.snake-board {
		position: relative;
		width: calc(var(--cell) * 12);
		height: calc(var(--cell) * 7);
	}

	.cell {
		position: absolute;
		left: calc(var(--x) * var(--cell));
		top: calc(var(--y) * var(--cell));
		width: var(--cell);
		height: var(--cell);
	}

	.body {
		background: var(--grass);
		box-shadow: inset 0 -3px 0 rgb(0 0 0 / 0.2);
	}

	.head {
		background: var(--emerald);
	}

	.apple {
		background: var(--redstone);
		animation: blink 1.4s steps(2, jump-none) infinite;
	}

	/* ----- wordle ----- */
	.words {
		display: grid;
		gap: 6px;
	}

	.word {
		display: flex;
		gap: 6px;
	}

	.tile {
		display: grid;
		place-items: center;
		width: 36px;
		height: 36px;
		background: #3b3a48;
		color: #fff6e0;
		font-family: var(--font-display);
		font-size: var(--pix-2);
		line-height: 1;
		box-shadow: var(--bevel);
	}

	.large .tile {
		width: 54px;
		height: 54px;
		font-size: var(--pix-4);
	}

	.tile.present {
		background: var(--gold);
		color: var(--on-tone);
	}

	.tile.correct {
		background: var(--grass);
		color: var(--on-tone);
	}

	/* ----- sudoku ----- */
	.sudoku,
	.block {
		display: grid;
		grid-template-columns: repeat(2, auto);
		gap: 2px;
	}

	.sudoku {
		gap: 4px;
		padding: 4px;
		background: var(--night-fg);
	}

	.block {
		background: color-mix(in srgb, var(--night-fg) 40%, var(--night));
	}

	.sq {
		width: calc(var(--cell) * 2.5);
		display: grid;
		place-items: center;
		aspect-ratio: 1;
		background: var(--night);
		font-family: var(--font-display);
		font-size: var(--pix-2);
		line-height: 1;
	}

	.large .sq {
		font-size: var(--pix-4);
	}

	.sq.selected {
		background: var(--sky);
		color: var(--on-tone);
	}

	/* ----- quiz ----- */
	.quiz {
		display: grid;
		grid-template-columns: repeat(4, calc(var(--cell) * 3.4));
		gap: 4px;
	}

	.quiz .field {
		display: grid;
		place-items: center;
		height: calc(var(--cell) * 2);
		background: var(--lapis);
		color: var(--gold);
		box-shadow: var(--bevel);
		font-family: var(--font-display);
		font-size: var(--pix-2);
		line-height: 1;
	}

	.quiz .field.played {
		background: color-mix(in srgb, var(--lapis) 35%, var(--night));
		box-shadow: none;
	}

	.quiz .field.open {
		background: var(--gold);
		color: var(--on-tone);
	}

	/* ----- chess ----- */
	.chess {
		display: grid;
		/* 32px squares (64 large): the 32-pixel pieces at whole pixels */
		grid-template-columns: repeat(4, calc(var(--cell) * 8 / 3));
		box-shadow: 0 0 0 var(--px) var(--night-fg);
	}

	.csq {
		display: grid;
		place-items: center;
		aspect-ratio: 1;
		background: #4c7639;
	}

	.csq.light {
		background: #c9b991;
	}

	.csq.last {
		box-shadow: inset 0 0 0 999px color-mix(in srgb, var(--gold) 50%, transparent);
	}

	.cp {
		width: 100%;
		height: 100%;
	}

	/* ----- minesweeper ----- */
	.field-board {
		display: grid;
		/* whole pixels per cell (×2, not ×2.2), so all cells and their edges are the same */
		grid-template-columns: repeat(6, calc(var(--cell) * 2));
		grid-auto-rows: calc(var(--cell) * 2);
		padding: 3px;
		background: #16120f;
	}

	.mcell {
		display: grid;
		place-items: center;
		background: color-mix(in srgb, var(--night-fg) 10%, var(--night));
		font-family: var(--font-display);
		font-size: var(--pix-2);
		line-height: 1;
	}

	.large .mcell {
		font-size: var(--pix-3);
		line-height: 28px;
	}

	.mcell.covered {
		background: var(--lava);
		color: var(--redstone);
		box-shadow: var(--bevel);
	}

	.mcell.covered.alt {
		background: color-mix(in srgb, var(--lava) 85%, #000);
	}

	.mcell.n1 {
		color: var(--sky);
	}

	.mcell.n2 {
		color: var(--grass);
	}

	.themed .mcell.n1 {
		color: var(--lapis);
	}

	.themed .mcell.n2 {
		color: color-mix(in oklab, var(--grass) 45%, var(--ink));
	}

	/* the dark theme's cells are dark: the blue of the board there */
	@media (prefers-color-scheme: dark) {
		:global(:root:not([data-theme='light'])) .themed .mcell.n1 {
			color: var(--sky);
		}
	}

	:global(:root[data-theme='dark']) .themed .mcell.n1 {
		color: var(--sky);
	}

	/* ----- pixel-ships ----- */
	.sea {
		display: grid;
		grid-template-columns: repeat(6, calc(var(--cell) * 1.5));
		grid-auto-rows: calc(var(--cell) * 1.5);
		box-shadow: 0 0 0 2px #16120f;
	}

	.wave {
		position: relative;
		background: #3f78cf;
		box-shadow: inset -1px -1px 0 rgb(255 255 255 / 0.12);
	}

	.wave.alt {
		background: #3870c4;
	}

	.wave.wreck {
		background: #3a2f2b;
	}

	.wave.hit::after,
	.wave.miss::after,
	.wave.seen::after,
	.wave.wreck::after {
		content: '';
		position: absolute;
		inset: 25%;
	}

	.wave.hit::after {
		background: var(--lava);
		box-shadow: inset 0 0 0 2px var(--redstone);
	}

	.wave.wreck::after {
		background:
			linear-gradient(45deg, transparent 40%, var(--redstone) 40% 60%, transparent 60%),
			linear-gradient(-45deg, transparent 40%, var(--redstone) 40% 60%, transparent 60%);
	}

	.wave.miss::after {
		inset: 40%;
		background: rgb(255 255 255 / 0.85);
	}

	.wave.seen {
		box-shadow: inset 0 0 0 2px var(--gold);
	}

	.wave.seen::after {
		inset: 32%;
		background: var(--gold);
		clip-path: polygon(50% 0, 100% 50%, 50% 100%, 0 50%);
	}

	/* ----- pixel-pasch ----- */
	.dice {
		display: flex;
		align-items: flex-end;
		gap: calc(var(--cell) / 2);
		padding-top: var(--cell);
	}

	/* ----- stadt-land-fluss ----- */
	.sheet {
		display: flex;
		align-items: center;
		gap: var(--cell);
	}

	.sheet-letter {
		display: grid;
		place-items: center;
		width: calc(var(--cell) * 6);
		height: calc(var(--cell) * 6);
		background: var(--gold);
		color: var(--on-tone);
		box-shadow: var(--bevel);
		font-family: var(--font-display);
		font-size: var(--pix-3);
		line-height: 28px;
	}

	.sheet-lines {
		display: grid;
		gap: var(--cell);
	}

	.sheet-line {
		display: block;
		width: calc(var(--cell) * var(--w));
		height: var(--cell);
		background: var(--amethyst);
	}

	.sheet-line.open {
		background: var(--gold);
		animation: blink 1.2s steps(1) infinite;
	}

	/* ----- puzzle ----- */
	.regions {
		display: grid;
		grid-template-columns: repeat(5, calc(var(--cell) * 2));
		gap: 2px;
	}

	.field {
		aspect-ratio: 1;
		background: color-mix(in srgb, var(--tone) 70%, var(--night));
	}

	.field.solved {
		background: var(--tone);
		box-shadow: var(--bevel), inset 0 0 0 calc(var(--cell) * 0.6) color-mix(in srgb, var(--tone) 60%, #fff);
	}
</style>
