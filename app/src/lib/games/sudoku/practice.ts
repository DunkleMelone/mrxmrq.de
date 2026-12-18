/**
 * Practising one technique: a position where that technique is the easiest next step, and the
 * check whether the player found it.
 *
 * The position comes from solving a fresh training puzzle the way a person would (singles first,
 * then the eliminations, easiest first) and stopping where the chosen technique is the easiest one
 * that helps. Singles are found on the candidates the digits leave (what the player sees without
 * notes); for eliminations the board comes with the candidates of that moment as notes, earlier
 * eliminations already struck.
 */

import { PEERS } from './logic.ts';
import { candidates, eliminations, generate, placements, toCells, toGrid, type Level, type Rng, type Step, type Technique } from './trainer.ts';

/** The techniques there are exercises for, easiest first (the order the solver tries them). */
export const PRACTICE = ['fullHouse', 'hiddenSingle', 'nakedSingle', 'pointing', 'claiming', 'nakedPair', 'hiddenPair', 'nakedTriple', 'xWing'] as const;
export type PracticeTechnique = (typeof PRACTICE)[number];

const SINGLES: Technique[] = ['fullHouse', 'hiddenSingle', 'nakedSingle'];
export const isSingle = (t: Technique) => SINGLES.includes(t);

/** the puzzles to look in: harder techniques only show up in harder puzzles */
const SOURCE: Record<PracticeTechnique, Level> = {
	fullHouse: 'medium',
	hiddenSingle: 'medium',
	nakedSingle: 'hard',
	pointing: 'hard',
	claiming: 'hard',
	nakedPair: 'hard',
	hiddenPair: 'expert',
	nakedTriple: 'expert',
	xWing: 'expert'
};

export interface Exercise {
	technique: PracticeTechnique;
	givens: string;
	solution: string;
	/** givens and the digits solved before this position */
	entries: string;
	/** the candidates as notes (eliminations), or none (singles) */
	notes: number[];
	/** every instance of the technique in this position; finding any one of them counts */
	steps: Step[];
}

/** A random position of one solve: where it counts, the instances of `technique` that are the easiest move. */
function positions(givens: string, technique: PracticeTechnique) {
	const found: { cells: number[]; cands: number[]; steps: Step[] }[] = [];
	const cells = toCells(givens);
	const cands = candidates(cells);
	const single = isSingle(technique);
	while (cells.includes(0)) {
		if (single) {
			// what the player sees: the candidates of the digits alone
			const plain = candidates(cells);
			const all = [...placements(cells, plain)];
			if (all[0]?.technique === technique) found.push({ cells: [...cells], cands: plain, steps: all.filter((s) => s.technique === technique) });
		}
		const forced = placements(cells, cands).next().value;
		if (forced?.place) {
			const { cell, digit } = forced.place;
			cells[cell] = digit;
			cands[cell] = 0;
			for (const p of PEERS[cell]) cands[p] &= ~(1 << (digit - 1));
			continue;
		}
		const all = [...eliminations(cells, cands)];
		if (!all.length) break;
		if (!single && all[0].technique === technique) {
			found.push({ cells: [...cells], cands: [...cands], steps: all.filter((s) => s.technique === technique) });
			break;
		}
		for (const { cell, mask } of all[0].removed) cands[cell] &= ~mask;
	}
	return found;
}

/**
 * An exercise for the technique, or null if none turned up within `budgetMs` (X-Wing is rare:
 * usually well under a second, now and then a few).
 */
export function findExercise(technique: PracticeTechnique, rng: Rng = Math.random, budgetMs = 8000): Exercise | null {
	const until = Date.now() + budgetMs;
	do {
		// any unique puzzle of the level will do, its rating doesn't matter: few attempts
		const puzzle = generate(SOURCE[technique], rng, 4) as ReturnType<typeof generate> | null;
		if (!puzzle) continue;
		const found = positions(puzzle.givens, technique);
		if (!found.length) continue;
		// singles turn up all through a solve: not the last few cells, where it's too easy
		const open = found.filter((f) => f.cells.filter((v) => !v).length >= 20);
		const pick = (open.length ? open : found)[Math.floor(rng() * (open.length || found.length))];
		return {
			technique,
			givens: puzzle.givens,
			solution: puzzle.solution,
			entries: toGrid(pick.cells),
			notes: isSingle(technique) ? Array(81).fill(0) : pick.cands,
			steps: pick.steps
		};
	} while (Date.now() < until);
	return null;
}

export type Verdict =
	/** the player did one instance: this step */
	| { kind: 'found'; step: Step }
	/** a digit that is wrong, or a note struck that is the cell's solution */
	| { kind: 'wrong'; cell: number; digit: number; struck: boolean }
	| { kind: 'open' };

/**
 * Where the player stands: `entries` and `notes` now, against the exercise. A single counts when
 * its digit is on the board, an elimination when all its candidates are gone from the notes.
 */
export function verdict(ex: Exercise, entries: string, notes: number[]): Verdict {
	for (let i = 0; i < 81; i++) {
		const v = Number(entries[i]);
		if (v && entries[i] !== ex.solution[i]) return { kind: 'wrong', cell: i, digit: v, struck: false };
		const want = 1 << (Number(ex.solution[i]) - 1);
		if (!v && ex.notes[i] & want && !(notes[i] & want)) return { kind: 'wrong', cell: i, digit: Number(ex.solution[i]), struck: true };
	}
	for (const step of ex.steps) {
		if (step.place ? entries[step.place.cell] === String(step.place.digit) : step.removed.every(({ cell, mask }) => !(notes[cell] & mask))) {
			return { kind: 'found', step };
		}
	}
	return { kind: 'open' };
}

type Tr = (de: string, en: string) => string;

/** What the player should do in an exercise of this technique. */
export function task(technique: PracticeTechnique, t: Tr): string {
	switch (technique) {
		case 'fullHouse':
			return t('Einer Zeile, Spalte oder einem Block fehlt nur noch eine Ziffer. Finde die Stelle und trag die Ziffer ein.', 'A row, column or box is missing just one digit. Find it and fill it in.');
		case 'hiddenSingle':
			return t('Eine Ziffer passt in einer Zeile, Spalte oder einem Block nur noch an eine Stelle. Finde sie und trag sie ein.', 'A digit fits only one cell of a row, column or box. Find it and fill it in.');
		case 'nakedSingle':
			return t('In ein Feld passt nur noch eine Ziffer, versteckte Einer gibt es gerade keine. Finde das Feld und trag die Ziffer ein.', 'Only one digit fits a cell, and there are no hidden singles right now. Find the cell and fill it in.');
		case 'pointing':
			return t('In einem Block kann eine Ziffer nur in einer Zeile oder Spalte stehen. Finde sie und streiche die Ziffer im Rest dieser Linie.', 'In a box a digit can only be in one row or column. Find it and strike the digit from the rest of that line.');
		case 'claiming':
			return t('In einer Zeile oder Spalte kann eine Ziffer nur in einem Block stehen. Finde sie und streiche die Ziffer im Rest des Blocks.', 'In a row or column a digit can only be in one box. Find it and strike the digit from the rest of that box.');
		case 'nakedPair':
			return t('Zwei Felder einer Einheit haben dieselben zwei Kandidaten. Finde sie und streiche die beiden Ziffern aus den übrigen Feldern der Einheit.', 'Two cells of a unit have the same two candidates. Find them and strike both digits from the other cells of that unit.');
		case 'hiddenPair':
			return t('Zwei Ziffern kommen in einer Einheit nur in denselben zwei Feldern vor. Finde sie und streiche dort alle anderen Kandidaten.', 'Two digits appear in only the same two cells of a unit. Find them and strike every other candidate from those cells.');
		case 'nakedTriple':
			return t('Drei Felder einer Einheit haben zusammen nur drei Ziffern. Finde sie und streiche diese Ziffern aus den übrigen Feldern der Einheit.', 'Three cells of a unit hold just three digits between them. Find them and strike those digits from the other cells of that unit.');
		case 'xWing':
			return t('Eine Ziffer hat in zwei Zeilen (oder Spalten) nur noch dieselben zwei Spalten (Zeilen). Finde sie und streiche die Ziffer im Rest dieser Spalten (Zeilen).', 'A digit has the same two columns left in two rows (or rows in two columns). Find it and strike the digit from the rest of those columns (rows).');
	}
}
