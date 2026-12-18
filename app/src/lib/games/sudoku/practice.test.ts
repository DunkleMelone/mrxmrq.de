import assert from 'node:assert/strict';
import { test } from 'node:test';
import { findExercise, isSingle, PRACTICE, task, verdict } from './practice.ts';
import { candidates, eliminations, placements, seeded, toCells } from './trainer.ts';

const de = (a: string) => a;

const put = (entries: string, cell: number, digit: number) => entries.slice(0, cell) + digit + entries.slice(cell + 1);

for (const technique of PRACTICE) {
	test(`${technique}: the technique is the easiest next step, and doing it counts`, () => {
		for (let seed = 1; seed <= 3; seed++) {
			const ex = findExercise(technique, seeded(seed * 131 + technique.length), 20000);
			assert.ok(ex, `${technique}: an exercise turns up`);
			assert.ok(task(technique, de).length > 40);
			assert.ok(ex.steps.length > 0 && ex.steps.every((s) => s.technique === technique));

			const cells = toCells(ex.entries);
			assert.ok([...ex.entries].every((v, i) => v === '0' || v === ex.solution[i]), 'the position agrees with the solution');
			for (const s of ex.steps) {
				if (s.place) assert.equal(String(s.place.digit), ex.solution[s.place.cell], 'a single places the right digit');
				for (const { cell, mask } of s.removed) assert.equal(mask & (1 << (Number(ex.solution[cell]) - 1)), 0, 'no step strikes the solution');
			}
			if (isSingle(technique)) {
				// on what the player sees (the digits alone) nothing easier is there
				assert.equal(placements(cells, candidates(cells)).next().value?.technique, technique);
				assert.ok(ex.notes.every((m) => m === 0));
			} else {
				// the notes are the candidates of the moment: no single, nothing easier
				assert.equal(placements(cells, ex.notes).next().value, undefined);
				assert.equal(eliminations(cells, ex.notes).next().value?.technique, technique);
			}

			assert.equal(verdict(ex, ex.entries, ex.notes).kind, 'open');
			const s = ex.steps[0];
			if (s.place) {
				assert.equal(verdict(ex, put(ex.entries, s.place.cell, s.place.digit), ex.notes).kind, 'found');
			} else {
				const notes = [...ex.notes];
				for (const { cell, mask } of s.removed) notes[cell] &= ~mask;
				const v = verdict(ex, ex.entries, notes);
				assert.equal(v.kind, 'found');
				// striking the solution of a cell is a mistake, even next to a found step
				const cell = ex.entries.indexOf('0');
				notes[cell] &= ~(1 << (Number(ex.solution[cell]) - 1));
				assert.deepEqual(verdict(ex, ex.entries, notes), { kind: 'wrong', cell, digit: Number(ex.solution[cell]), struck: true });
			}
			// a wrong digit is a mistake
			const empty = ex.entries.indexOf('0');
			const bad = (Number(ex.solution[empty]) % 9) + 1;
			assert.deepEqual(verdict(ex, put(ex.entries, empty, bad), ex.notes), { kind: 'wrong', cell: empty, digit: bad, struck: false });
		}
	});
}
