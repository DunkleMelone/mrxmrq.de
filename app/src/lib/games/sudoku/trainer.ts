/**
 * The Sudoku training: puzzles made in the browser and hints that explain the next logical step.
 *
 * Nothing here talks to the server: training puzzles are generated locally (like `api/sudoku.py`:
 * a random full grid, cells removed in symmetric pairs while the solution stays unique, rated by
 * the human techniques below), so they never count for leaderboards, streaks or coins, and the
 * hints only ever see the training board. 9 × 9 only.
 *
 * A hint is a short chain of steps a person can follow: eliminations (pointing, pairs, X-Wing, …)
 * on the candidates the placed digits leave, until one cell is forced, then that placement. A wrong
 * digit on the board comes first, and a board that needs more than these techniques gets the
 * solution of its most constrained cell (`guess`).
 */

import { PEERS } from './logic.ts';

export type UnitKind = 'row' | 'col' | 'box';

export interface Unit {
	kind: UnitKind;
	/** 0–8: row, column, or box left to right, top to bottom */
	index: number;
	cells: number[];
}

export type Technique =
	| 'mistake'
	| 'fullHouse'
	| 'hiddenSingle'
	| 'nakedSingle'
	| 'pointing'
	| 'claiming'
	| 'nakedPair'
	| 'hiddenPair'
	| 'nakedTriple'
	| 'xWing'
	| 'guess';

/** How demanding each technique is (as `rate` in api/sudoku.py: 1 singles … 4 beyond these). */
export const TECHNIQUE_LEVEL: Record<Technique, number> = {
	mistake: 0,
	fullHouse: 1,
	hiddenSingle: 1,
	nakedSingle: 1,
	pointing: 2,
	claiming: 2,
	nakedPair: 2,
	hiddenPair: 3,
	nakedTriple: 3,
	xWing: 3,
	guess: 4
};

export interface Step {
	technique: Technique;
	/** rows, columns and boxes the step is about */
	units: Unit[];
	/** the cells that make the pattern (or the wrong cells of a `mistake`) */
	cells: number[];
	/** the digits of the pattern */
	digits: number[];
	/** the digit this step puts in (singles, guess) */
	place?: { cell: number; digit: number };
	/** candidates the step rules out: per cell a mask of digits */
	removed: { cell: number; mask: number }[];
}

export interface Hint {
	/** eliminations first, the last step places a digit (or names the mistakes) */
	steps: Step[];
}

export type Level = 'easy' | 'medium' | 'hard' | 'expert';

export const LEVELS: Level[] = ['easy', 'medium', 'hard', 'expert'];

// ---------- the grid ----------

const ALL = 0x1ff;
const bit = (d: number) => 1 << (d - 1);
export const digitsOf = (mask: number) => [1, 2, 3, 4, 5, 6, 7, 8, 9].filter((d) => mask & bit(d));
const ones = (mask: number) => {
	let k = 0;
	for (let m = mask; m; m &= m - 1) k++;
	return k;
};

const ROWS: Unit[] = Array.from({ length: 9 }, (_, r) => ({ kind: 'row', index: r, cells: Array.from({ length: 9 }, (_, c) => r * 9 + c) }));
const COLS: Unit[] = Array.from({ length: 9 }, (_, c) => ({ kind: 'col', index: c, cells: Array.from({ length: 9 }, (_, r) => r * 9 + c) }));
const BOXES: Unit[] = Array.from({ length: 9 }, (_, b) => ({
	kind: 'box',
	index: b,
	cells: Array.from({ length: 9 }, (_, k) => (Math.floor(b / 3) * 3 + Math.floor(k / 3)) * 9 + (b % 3) * 3 + (k % 3))
}));
/** boxes first: a hidden single in a box is the one people spot first */
export const UNITS: Unit[] = [...BOXES, ...ROWS, ...COLS];

export const rowOf = (i: number) => ROWS[Math.floor(i / 9)];
export const colOf = (i: number) => COLS[i % 9];
export const boxOf = (i: number) => BOXES[Math.floor(i / 27) * 3 + Math.floor((i % 9) / 3)];

/** "530070000…" → [5, 3, 0, …] */
export const toCells = (grid: string) => [...grid].map((s) => Number(s) || 0);
export const toGrid = (cells: number[]) => cells.join('');

/** Candidates of every empty cell: the digits none of its peers holds (0 for filled cells). */
export function candidates(cells: number[]): number[] {
	return cells.map((v, i) => {
		if (v) return 0;
		let mask = ALL;
		for (const p of PEERS[i]) if (cells[p]) mask &= ~bit(cells[p]);
		return mask;
	});
}

function put(cells: number[], cands: number[], i: number, d: number) {
	cells[i] = d;
	cands[i] = 0;
	for (const p of PEERS[i]) cands[p] &= ~bit(d);
}

function strike(cands: number[], step: Step) {
	for (const { cell, mask } of step.removed) cands[cell] &= ~mask;
}

const without = (cells: number[], skip: number[]) => cells.filter((i) => !skip.includes(i));

/** Cells of `among` that still have digit d as a candidate, as removals (empty if none). */
function removals(cands: number[], among: number[], mask: number) {
	return among.filter((i) => cands[i] & mask).map((cell) => ({ cell, mask: cands[cell] & mask }));
}

// ---------- placements ----------

/** Every forced digit on the board, easiest first: last cells of units, hidden singles, naked singles. */
export function* placements(cells: number[], cands: number[]): Generator<Step> {
	for (const unit of UNITS) {
		const empty = unit.cells.filter((i) => !cells[i]);
		if (empty.length !== 1) continue;
		let present = 0;
		for (const i of unit.cells) if (cells[i]) present |= bit(cells[i]);
		const [digit] = digitsOf(ALL & ~present);
		if (digit && cands[empty[0]] & bit(digit)) {
			yield { technique: 'fullHouse', units: [unit], cells: empty, digits: [digit], place: { cell: empty[0], digit }, removed: [] };
		}
	}
	for (const unit of UNITS) {
		for (let d = 1; d <= 9; d++) {
			if (unit.cells.some((i) => cells[i] === d)) continue;
			const spots = unit.cells.filter((i) => cands[i] & bit(d));
			if (spots.length === 1) {
				yield { technique: 'hiddenSingle', units: [unit], cells: spots, digits: [d], place: { cell: spots[0], digit: d }, removed: [] };
			}
		}
	}
	for (let i = 0; i < 81; i++) {
		if (!cells[i] && ones(cands[i]) === 1) {
			const digit = digitsOf(cands[i])[0];
			yield { technique: 'nakedSingle', units: [rowOf(i), colOf(i), boxOf(i)], cells: [i], digits: [digit], place: { cell: i, digit }, removed: [] };
		}
	}
}

/** The easiest forced digit on the board, or null. */
export function placement(cells: number[], cands: number[]): Step | null {
	return placements(cells, cands).next().value ?? null;
}

// ---------- eliminations, easiest first ----------

function* pointing(cells: number[], cands: number[]): Generator<Step> {
	for (const box of BOXES) {
		for (let d = 1; d <= 9; d++) {
			const spots = box.cells.filter((i) => cands[i] & bit(d));
			if (spots.length < 2) continue;
			for (const line of [rowOf(spots[0]), colOf(spots[0])]) {
				if (!spots.every((i) => line.cells.includes(i))) continue;
				const removed = removals(cands, without(line.cells, box.cells), bit(d));
				if (removed.length) yield { technique: 'pointing', units: [box, line], cells: spots, digits: [d], removed };
			}
		}
	}
}

function* claiming(cells: number[], cands: number[]): Generator<Step> {
	for (const line of [...ROWS, ...COLS]) {
		for (let d = 1; d <= 9; d++) {
			const spots = line.cells.filter((i) => cands[i] & bit(d));
			if (spots.length < 2) continue;
			const box = boxOf(spots[0]);
			if (!spots.every((i) => box.cells.includes(i))) continue;
			const removed = removals(cands, without(box.cells, line.cells), bit(d));
			if (removed.length) yield { technique: 'claiming', units: [line, box], cells: spots, digits: [d], removed };
		}
	}
}

/** Groups of `size` cells, in order. */
function combos(items: number[], size: number): number[][] {
	if (size === 0) return [[]];
	return items.flatMap((first, k) => combos(items.slice(k + 1), size - 1).map((rest) => [first, ...rest]));
}

function* nakedSubsets(cells: number[], cands: number[], size: 2 | 3): Generator<Step> {
	for (const unit of UNITS) {
		const small = unit.cells.filter((i) => !cells[i] && ones(cands[i]) >= 2 && ones(cands[i]) <= size);
		for (const group of combos(small, size)) {
			const mask = group.reduce((m, i) => m | cands[i], 0);
			if (ones(mask) !== size) continue;
			const removed = removals(cands, without(unit.cells, group), mask);
			if (removed.length) yield { technique: size === 2 ? 'nakedPair' : 'nakedTriple', units: [unit], cells: group, digits: digitsOf(mask), removed };
		}
	}
}

function* hiddenPairs(cells: number[], cands: number[]): Generator<Step> {
	for (const unit of UNITS) {
		const where = new Map<number, number[]>();
		for (let d = 1; d <= 9; d++) {
			const spots = unit.cells.filter((i) => cands[i] & bit(d));
			if (spots.length === 2) where.set(d, spots);
		}
		const twos = [...where.keys()];
		for (let a = 0; a < twos.length; a++) {
			for (let b = a + 1; b < twos.length; b++) {
				const pa = where.get(twos[a])!;
				const pb = where.get(twos[b])!;
				if (pa[0] !== pb[0] || pa[1] !== pb[1]) continue;
				const keep = bit(twos[a]) | bit(twos[b]);
				const removed = removals(cands, pa, ALL & ~keep);
				if (removed.length) yield { technique: 'hiddenPair', units: [unit], cells: pa, digits: [twos[a], twos[b]], removed };
			}
		}
	}
}

function* xWings(cells: number[], cands: number[]): Generator<Step> {
	for (const [lines, across] of [
		[ROWS, COLS],
		[COLS, ROWS]
	] as const) {
		for (let d = 1; d <= 9; d++) {
			const spots = lines.map((line) => line.cells.map((i, k) => (cands[i] & bit(d) ? k : -1)).filter((k) => k >= 0));
			for (let a = 0; a < 9; a++) {
				if (spots[a].length !== 2) continue;
				for (let b = a + 1; b < 9; b++) {
					if (spots[b].length !== 2 || spots[b][0] !== spots[a][0] || spots[b][1] !== spots[a][1]) continue;
					const corners = [lines[a], lines[b]].flatMap((line) => spots[a].map((k) => line.cells[k]));
					const crossing = spots[a].map((k) => across[k]);
					const removed = removals(cands, without(crossing.flatMap((u) => u.cells), corners), bit(d));
					if (removed.length) yield { technique: 'xWing', units: [lines[a], lines[b], ...crossing], cells: corners, digits: [d], removed };
				}
			}
		}
	}
}

/** Every elimination on the board, easiest technique first. */
export function* eliminations(cells: number[], cands: number[]): Generator<Step> {
	yield* pointing(cells, cands);
	yield* claiming(cells, cands);
	yield* nakedSubsets(cells, cands, 2);
	yield* hiddenPairs(cells, cands);
	yield* nakedSubsets(cells, cands, 3);
	yield* xWings(cells, cands);
}

// ---------- hints ----------

/**
 * The next step for the board `entries` (givens and the player's digits) of a puzzle with this
 * `solution`; null when it is solved. Ignores the player's notes: the candidates are what the
 * digits on the board leave.
 */
export function hint(entries: string, solution: string): Hint | null {
	const cells = toCells(entries);
	const wrong = cells.flatMap((v, i) => (v && v !== Number(solution[i]) ? [i] : []));
	if (wrong.length) return { steps: [{ technique: 'mistake', units: [], cells: wrong, digits: [], removed: [] }] };
	if (!cells.includes(0)) return null;

	const cands = candidates(cells);
	const steps: Step[] = [];
	while (steps.length < 6) {
		const forced = placement(cells, cands);
		if (forced) return { steps: [...steps, forced] };
		let first: Step | null = null;
		for (const step of eliminations(cells, cands)) {
			first ??= step;
			// prefer an elimination that forces a digit right away: the shortest explanation
			const after = [...cands];
			strike(after, step);
			const next = placement(cells, after);
			if (next) return { steps: [...steps, step, next] };
		}
		if (!first) break;
		strike(cands, first);
		steps.push(first);
	}
	// beyond these techniques: the empty cell with the fewest candidates, from the solution
	let best = -1;
	for (let i = 0; i < 81; i++) if (!cells[i] && (best < 0 || ones(cands[i]) < ones(cands[best]))) best = i;
	const digit = Number(solution[best]);
	return { steps: [{ technique: 'guess', units: [], cells: [best], digits: digitsOf(cands[best]), place: { cell: best, digit }, removed: [] }] };
}

// ---------- rating and generating ----------

/** The hardest level of technique the puzzle needs (4: more than these). */
export function rate(givens: number[]): number {
	const cells = [...givens];
	const cands = candidates(cells);
	let hardest = 1;
	while (cells.includes(0)) {
		if (cells.some((v, i) => !v && !cands[i])) return 4;
		const forced = placement(cells, cands);
		if (forced?.place) {
			put(cells, cands, forced.place.cell, forced.place.digit);
			continue;
		}
		const step: Step | undefined = eliminations(cells, cands).next().value;
		if (!step) return 4;
		hardest = Math.max(hardest, TECHNIQUE_LEVEL[step.technique]);
		strike(cands, step);
	}
	return hardest;
}

/** Number of solutions, counting stops at `limit`. */
export function countSolutions(grid: number[], limit = 2): number {
	const cells = [...grid];
	let found = 0;
	const search = (): boolean => {
		let best = -1;
		let bestMask = 0;
		let bestN = 10;
		for (let i = 0; i < 81; i++) {
			if (cells[i]) continue;
			let mask = ALL;
			for (const p of PEERS[i]) if (cells[p]) mask &= ~bit(cells[p]);
			const k = ones(mask);
			if (k < bestN) {
				best = i;
				bestMask = mask;
				bestN = k;
				if (k <= 1) break;
			}
		}
		if (best < 0) return ++found >= limit;
		for (const d of digitsOf(bestMask)) {
			cells[best] = d;
			if (search()) return true;
		}
		cells[best] = 0;
		return false;
	};
	search();
	return found;
}

export type Rng = () => number;

/** A seeded random source (mulberry32), for tests and repeatable puzzles. */
export function seeded(seed: number): Rng {
	let a = seed >>> 0;
	return () => {
		a = (a + 0x6d2b79f5) >>> 0;
		let t = a;
		t = Math.imul(t ^ (t >>> 15), t | 1);
		t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
		return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
	};
}

function shuffle<T>(list: T[], rng: Rng): T[] {
	for (let i = list.length - 1; i > 0; i--) {
		const j = Math.floor(rng() * (i + 1));
		[list[i], list[j]] = [list[j], list[i]];
	}
	return list;
}

function fullGrid(rng: Rng): number[] {
	const cells = Array(81).fill(0);
	const fill = (i: number): boolean => {
		if (i === 81) return true;
		for (const d of shuffle([1, 2, 3, 4, 5, 6, 7, 8, 9], rng)) {
			if (PEERS[i].every((p) => cells[p] !== d)) {
				cells[i] = d;
				if (fill(i + 1)) return true;
			}
		}
		cells[i] = 0;
		return false;
	};
	fill(0);
	return cells;
}

/** (fewest givens, most givens, accepted levels): the same targets as the server's free Sudokus. */
const TARGETS: Record<Level, [number, number, number[]]> = {
	easy: [36, 40, [1]],
	medium: [29, 34, [1]],
	hard: [24, 30, [2, 3]],
	expert: [20, 27, [3, 4]]
};

export interface TrainingPuzzle {
	givens: string;
	solution: string;
	difficulty: Level;
	/** what `rate` gave it */
	rating: number;
}

/** A training puzzle of the level; takes some milliseconds (expert up to about a second). */
export function generate(difficulty: Level, rng: Rng = Math.random, attempts = 300): TrainingPuzzle {
	const [fewest, most, levels] = TARGETS[difficulty];
	let fallback: TrainingPuzzle | null = null;
	for (let attempt = 0; attempt < attempts; attempt++) {
		const solution = fullGrid(rng);
		const grid = [...solution];
		let givens = 81;
		for (const i of shuffle(Array.from({ length: 41 }, (_, k) => k), rng)) {
			const pair = i === 40 ? [40] : [i, 80 - i];
			if (givens - pair.length < fewest) continue;
			for (const j of pair) grid[j] = 0;
			if (countSolutions(grid) === 1) givens -= pair.length;
			else for (const j of pair) grid[j] = solution[j];
		}
		// easier puzzles keep more givens: put pairs of the solution back up to a target
		const target = fewest + Math.floor(rng() * (most - fewest + 1));
		for (const i of shuffle(Array.from({ length: 41 }, (_, k) => k).filter((k) => !grid[k]), rng)) {
			if (givens >= target) break;
			for (const j of i === 40 ? [40] : [i, 80 - i]) {
				if (!grid[j]) {
					grid[j] = solution[j];
					givens++;
				}
			}
		}
		if (givens > most) continue;
		const rating = rate(grid);
		const puzzle = { givens: toGrid(grid), solution: toGrid(solution), difficulty, rating };
		if (levels.includes(rating)) return puzzle;
		fallback ??= puzzle;
	}
	return fallback!;
}

// ---------- words ----------

type Tr = (de: string, en: string) => string;

const BOX_NAMES: [string, string][] = [
	['oben links', 'top left'],
	['oben in der Mitte', 'top middle'],
	['oben rechts', 'top right'],
	['links in der Mitte', 'middle left'],
	['in der Mitte', 'centre'],
	['rechts in der Mitte', 'middle right'],
	['unten links', 'bottom left'],
	['unten in der Mitte', 'bottom middle'],
	['unten rechts', 'bottom right']
];

/** "Z4 S7" / "R4C7" */
export const cellName = (i: number, t: Tr) => t(`Z${Math.floor(i / 9) + 1} S${(i % 9) + 1}`, `R${Math.floor(i / 9) + 1}C${(i % 9) + 1}`);

/** "Zeile 4", "Spalte 7", "Block oben links" / "row 4", "the top left box" */
export function unitName(unit: Unit, t: Tr): string {
	if (unit.kind === 'row') return t(`Zeile ${unit.index + 1}`, `row ${unit.index + 1}`);
	if (unit.kind === 'col') return t(`Spalte ${unit.index + 1}`, `column ${unit.index + 1}`);
	const [de, en] = BOX_NAMES[unit.index];
	return t(`Block ${de}`, `the ${en} box`);
}

/** "in Zeile 4", "im Block oben links" / "in row 4", "in the top left box" */
export function inUnit(unit: Unit, t: Tr): string {
	return unit.kind === 'box' ? t(`im ${unitName(unit, t)}`, `in ${unitName(unit, t)}`) : t(`in ${unitName(unit, t)}`, `in ${unitName(unit, t)}`);
}

const cap = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
/** English article: "a 5", "an 8" */
export const an = (digit: number) => `${digit === 8 ? 'an' : 'a'} ${digit}`;

const list = (items: string[], t: Tr) => (items.length < 2 ? items.join('') : `${items.slice(0, -1).join(', ')} ${t('und', 'and')} ${items[items.length - 1]}`);

export function techniqueName(technique: Technique, t: Tr): string {
	return {
		mistake: t('Fehler im Brett', 'Mistake on the board'),
		fullHouse: t('Letztes freies Feld', 'Full house'),
		hiddenSingle: t('Versteckter Einer', 'Hidden single'),
		nakedSingle: t('Nackter Einer', 'Naked single'),
		pointing: t('Zeigendes Paar', 'Pointing'),
		claiming: t('Block-Linien-Reduktion', 'Box/line reduction'),
		nakedPair: t('Nacktes Paar', 'Naked pair'),
		hiddenPair: t('Verstecktes Paar', 'Hidden pair'),
		nakedTriple: t('Nackter Dreier', 'Naked triple'),
		xWing: 'X-Wing',
		guess: t('Ohne Technik', 'No technique')
	}[technique];
}

/** A gentle push: where to look, without the answer. */
export function nudge(step: Step, t: Tr): string {
	const where = step.units[0] ? inUnit(step.units[0], t) : '';
	switch (step.technique) {
		case 'mistake':
			return t('Auf dem Brett steht schon eine falsche Ziffer. Finde sie, bevor du weitermachst.', 'There’s already a wrong digit on the board. Find it before you go on.');
		case 'fullHouse':
			return t(`${cap(where)} fehlt nur noch eine Ziffer.`, `Only one digit is missing ${where}.`);
		case 'hiddenSingle':
			return t(`Schau ${where}: Wo kann die ${step.digits[0]} hin?`, `Look ${where}: where can the ${step.digits[0]} go?`);
		case 'nakedSingle':
			return t(`Schau dir ${cellName(step.cells[0], t)} an: Welche Ziffern sind dort noch möglich?`, `Look at ${cellName(step.cells[0], t)}: which digits are still possible there?`);
		case 'guess':
			return t('Hier helfen die Grundtechniken nicht weiter. Ein Feld mit wenigen Möglichkeiten ist der beste Ansatz.', 'The basic techniques don’t get further here. A cell with few options is the best way in.');
		default:
			return t(`Technik: ${techniqueName(step.technique, t)}. Schau ${where}.`, `Technique: ${techniqueName(step.technique, t)}. Look ${where}.`);
	}
}

/** The full reasoning of one step. */
export function explain(step: Step, t: Tr): string {
	const d = step.digits;
	const cells = list(step.cells.map((i) => cellName(i, t)), t);
	const struck = list(step.removed.map((r) => cellName(r.cell, t)), t);
	const [u0, u1] = step.units;
	switch (step.technique) {
		case 'mistake':
			return step.cells.length === 1
				? t(`Die Ziffer in ${cells} stimmt nicht. Lösche sie und denk das Feld noch einmal durch.`, `The digit in ${cells} is wrong. Erase it and think that cell through again.`)
				: t(`Die Ziffern in ${cells} stimmen nicht. Lösche sie und denk die Felder noch einmal durch.`, `The digits in ${cells} are wrong. Erase them and think those cells through again.`);
		case 'fullHouse':
			return t(`${cap(inUnit(u0, t))} stehen schon acht Ziffern. Nur die ${d[0]} fehlt, also gehört sie nach ${cells}.`, `Eight digits are already ${inUnit(u0, t)}. Only the ${d[0]} is missing, so it goes into ${cells}.`);
		case 'hiddenSingle':
			return t(
				`${cap(inUnit(u0, t))} kann die ${d[0]} nur noch nach ${cells}. Jedes andere freie Feld sieht schon eine ${d[0]} in seiner Zeile, Spalte oder seinem Block, oder sie wurde dort schon ausgeschlossen.`,
				`${cap(inUnit(u0, t))} the ${d[0]} can only go into ${cells}. Every other empty cell already sees ${an(d[0])} in its row, column or box, or it was ruled out there.`
			);
		case 'nakedSingle':
			return t(
				`${cells} sieht in Zeile, Spalte und Block schon alle Ziffern außer der ${d[0]}. Also muss dort die ${d[0]} hin.`,
				`${cells} already sees every digit but the ${d[0]} in its row, column and box. So the ${d[0]} goes there.`
			);
		case 'pointing':
			return t(
				`${cap(inUnit(u0, t))} kann die ${d[0]} nur in ${cells} stehen, und die liegen alle ${inUnit(u1, t)}. Die ${d[0]} dieses Blocks steht also sicher ${inUnit(u1, t)}, und im Rest von ${unitName(u1, t)} kann keine ${d[0]} mehr stehen. Sie fällt weg aus ${struck}.`,
				`${cap(inUnit(u0, t))} the ${d[0]} can only be in ${cells}, and they all lie ${inUnit(u1, t)}. So that box’s ${d[0]} is surely ${inUnit(u1, t)}, and the rest of ${unitName(u1, t)} can’t have ${an(d[0])}. It goes from ${struck}.`
			);
		case 'claiming':
			return t(
				`${cap(inUnit(u0, t))} kann die ${d[0]} nur in ${cells} stehen, und die liegen alle ${inUnit(u1, t)}. Dieser Block bekommt seine ${d[0]} also dort, und seine übrigen Felder können keine ${d[0]} mehr haben. Sie fällt weg aus ${struck}.`,
				`${cap(inUnit(u0, t))} the ${d[0]} can only be in ${cells}, all of them ${inUnit(u1, t)}. So that box gets its ${d[0]} there, and its other cells can’t have ${an(d[0])}. It goes from ${struck}.`
			);
		case 'nakedPair':
		case 'nakedTriple': {
			const pair = step.cells.length === 2;
			return t(
				`${cells} können nur ${list(d.map(String), t)} enthalten. ${pair ? 'Zwei Felder, zwei Ziffern' : 'Drei Felder, drei Ziffern'}: Diese Ziffern sind ${inUnit(u0, t)} damit vergeben. Die anderen Felder dort können sie nicht mehr haben, sie fallen weg aus ${struck}.`,
				`${cells} can only hold ${list(d.map(String), t)}. ${pair ? 'Two cells, two digits' : 'Three cells, three digits'}: those digits are taken ${inUnit(u0, t)}, so the other cells there can’t have them. They go from ${struck}.`
			);
		}
		case 'hiddenPair':
			return t(
				`${cap(inUnit(u0, t))} können die ${d[0]} und die ${d[1]} nur in ${cells} stehen. Diese zwei Felder sind also für die beiden reserviert, alle anderen Möglichkeiten fallen dort weg.`,
				`${cap(inUnit(u0, t))} the ${d[0]} and the ${d[1]} can only go into ${cells}. So those two cells are kept for them, and every other option there goes.`
			);
		case 'xWing': {
			const [a, b, c1, c2] = step.units;
			return t(
				`In ${unitName(a, t)} und ${unitName(b, t)} hat die ${d[0]} jeweils nur zwei mögliche Felder, und die liegen genau in ${unitName(c1, t)} und ${unitName(c2, t)} (${cells}). Wie es auch ausgeht: Diese beiden Linien bekommen ihre ${d[0]} von dort. Sie fällt weg aus ${struck}.`,
				`In ${unitName(a, t)} and ${unitName(b, t)} the ${d[0]} has only two spots each, lined up in ${unitName(c1, t)} and ${unitName(c2, t)} (${cells}). Either way, those two lines get their ${d[0]} from there. It goes from ${struck}.`
			);
		}
		case 'guess':
			return t(
				`Mit Einern, Paaren, Dreiern und X-Wing kommt man hier nicht weiter. In ${cells} sind nur noch ${list(d.map(String), t)} möglich, richtig ist die ${step.place!.digit}.`,
				`Singles, pairs, triples and X-Wing don’t get any further here. Only ${list(d.map(String), t)} are possible in ${cells}; the right one is the ${step.place!.digit}.`
			);
	}
}
