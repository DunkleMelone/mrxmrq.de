import assert from 'node:assert/strict';
import { test } from 'node:test';
import { countSolutions, explain, generate, hint, LEVELS, nudge, rate, seeded, toCells, type Step } from './trainer.ts';

const de = (a: string) => a;
const en = (_: string, b: string) => b;

// a puzzle that needs only singles, and one with its known solution
const EASY = '530070000600195000098000060800060003400803001700020006060000280000419005000080079';
const EASY_SOLUTION = '534678912672195348198342567859761423426853791713924856961537284287419635345286179';

/** Plays a puzzle to the end with hints only; checks that no step contradicts the solution. */
function playWithHints(givens: string, solution: string): Set<string> {
	let entries = givens;
	const used = new Set<string>();
	for (let guard = 0; guard < 81; guard++) {
		const h = hint(entries, solution);
		if (!h) return used;
		for (const step of h.steps) {
			used.add(step.technique);
			for (const { cell, mask } of step.removed) {
				assert.equal(mask & (1 << (Number(solution[cell]) - 1)), 0, `${step.technique} must not strike the solution of cell ${cell}`);
			}
			assert.ok(explain(step, de).length > 20 && explain(step, en).length > 20 && nudge(step, de).length > 10);
			assert.ok(!/undefined|NaN/.test(explain(step, de) + explain(step, en) + nudge(step, de) + nudge(step, en)), explain(step, de));
		}
		const last: Step = h.steps[h.steps.length - 1];
		assert.ok(last.place, 'a hint ends with a placement');
		assert.equal(String(last.place.digit), solution[last.place.cell], `${last.technique} places the right digit`);
		assert.equal(entries[last.place.cell], '0');
		entries = entries.slice(0, last.place.cell) + last.place.digit + entries.slice(last.place.cell + 1);
	}
	throw new Error('not solved within 81 hints');
}

test('a solved board needs no hint', () => {
	assert.equal(hint(EASY_SOLUTION, EASY_SOLUTION), null);
});

test('a wrong digit comes first', () => {
	// R1C3 is empty in the puzzle and 4 in the solution: a 2 there is wrong
	const entries = EASY.slice(0, 2) + '2' + EASY.slice(3);
	const h = hint(entries, EASY_SOLUTION)!;
	assert.equal(h.steps.length, 1);
	assert.equal(h.steps[0].technique, 'mistake');
	assert.deepEqual(h.steps[0].cells, [2]);
});

test('the easy example is solved with singles only', () => {
	assert.equal(rate(toCells(EASY)), 1);
	const used = playWithHints(EASY, EASY_SOLUTION);
	for (const t of used) assert.ok(['fullHouse', 'hiddenSingle', 'nakedSingle'].includes(t), t);
});

test('generated puzzles: unique, on target, and hints solve them soundly', () => {
	const givensRange = { easy: [36, 40], medium: [29, 34], hard: [24, 30], expert: [20, 27] } as const;
	const techniques = new Set<string>();
	for (const level of LEVELS) {
		for (let seed = 1; seed <= 4; seed++) {
			const started = performance.now();
			const p = generate(level, seeded(seed * 97 + level.length));
			const ms = performance.now() - started;
			const cells = toCells(p.givens);
			const givens = cells.filter(Boolean).length;
			assert.equal(countSolutions(cells), 1, `${level} has one solution`);
			assert.ok(givens >= givensRange[level][0] && givens <= givensRange[level][1], `${level}: ${givens} givens`);
			assert.equal(rate(cells), p.rating);
			assert.ok([...p.givens].every((g, i) => g === '0' || g === p.solution[i]));
			assert.ok(ms < 5000, `${level} took ${Math.round(ms)} ms`);
			for (const t of playWithHints(p.givens, p.solution)) techniques.add(t);
		}
	}
	// harder levels really use more than singles
	assert.ok([...techniques].some((t) => !['fullHouse', 'hiddenSingle', 'nakedSingle'].includes(t)), [...techniques].join());
});
