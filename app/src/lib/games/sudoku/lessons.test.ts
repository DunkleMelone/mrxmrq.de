import assert from 'node:assert/strict';
import { test } from 'node:test';
import { lesson, lessonStep, LESSON_POSITIONS } from './lessons.ts';
import { PRACTICE, isSingle } from './practice.ts';
import { candidates, countSolutions, eliminations, placements } from './trainer.ts';

const de = (a: string) => a;
const en = (_: string, b: string) => b;

test('every technique has a lesson', () => {
	assert.deepEqual(Object.keys(LESSON_POSITIONS).sort(), [...PRACTICE].sort());
});

for (const technique of PRACTICE) {
	test(`${technique}: the example shows the technique as the easiest step`, () => {
		const { cells, notes, step } = lessonStep(technique);
		assert.equal(step.technique, technique);
		assert.equal(countSolutions(cells), 1, 'the example position has one solution');
		if (isSingle(technique)) {
			assert.equal(placements(cells, candidates(cells)).next().value?.technique, technique);
		} else {
			// the candidates are a real state: never more than the digits leave, no single, nothing easier
			const plain = candidates(cells);
			assert.ok(notes.every((m, i) => (m & ~plain[i]) === 0));
			assert.equal(placements(cells, notes).next().value, undefined);
			assert.equal(eliminations(cells, notes).next().value?.technique, technique);
		}

		for (const t of [de, en]) {
			const frames = lesson(technique, t);
			assert.ok(frames.length >= 5, 'position, focus, pattern, conclusion, result');
			for (const f of frames) {
				assert.ok(f.caption.length > 20 && f.title.length > 1, `${technique}: ${f.title}`);
				assert.ok(!/undefined|NaN|\$\{/.test(f.caption + f.title), f.caption);
				assert.equal(f.entries.length, 81);
				assert.equal(f.notes.length, 81);
			}
			// the last frame has one more digit than the first
			const filled = (e: string) => [...e].filter((c) => c !== '0').length;
			assert.equal(filled(frames.at(-1)!.entries), filled(frames[0].entries) + 1);
		}
		if (!isSingle(technique)) assert.equal(lesson(technique, de).length, 7, 'an elimination lesson ends with the digit it frees');
	});
}
