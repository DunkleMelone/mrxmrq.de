import assert from 'node:assert/strict';
import { test } from 'node:test';
import { evalText, graphPath, moveComment, whiteShare, winChance, type Analysis } from './analysis.ts';

test('evaluations as text and as the eval bar', () => {
	assert.equal(evalText({ cp: 134, mate: null }), '+1.3');
	assert.equal(evalText({ cp: -40, mate: null }), '−0.4');
	assert.equal(evalText({ cp: 2, mate: null }), '0.0');
	assert.equal(evalText({ cp: 99_997, mate: 3 }), 'M3');
	assert.equal(evalText({ cp: -99_998, mate: -2 }), '−M2');
	assert.equal(evalText({ cp: -100_000, mate: 0 }), '0-1');
	assert.equal(whiteShare({ cp: 0, mate: null }), 50);
	assert.equal(whiteShare({ cp: 99_999, mate: 1 }), 100);
	assert.ok(whiteShare({ cp: 300, mate: null }) > 75);
	assert.ok(winChance(-300) < 25);
});

test('the eval graph closes along the bottom', () => {
	assert.equal(graphPath([{ cp: 0, mate: null }, { cp: 100_000, mate: 0 }], 10), 'M0 50L10 0L10 100L0 100Z');
	assert.equal(graphPath([{ cp: 0, mate: null }], 10), '');
});

test('a sentence per move', () => {
	const analysis: Analysis = {
		version: 1,
		depth: 16,
		positions: [
			{ cp: 20, mate: null, best: 'e2e4', bestSan: 'e4' },
			{ cp: -60, mate: null, best: 'e7e5', bestSan: 'e5' },
			{ cp: -50, mate: null, best: 'a2a3', bestSan: 'a3' },
			{ cp: -99_999, mate: -1, best: 'd8h4', bestSan: 'Qh4#' },
			{ cp: -100_000, mate: 0, best: null, bestSan: null }
		],
		moves: [
			{ grade: 'good', loss: 7.3 },
			{ grade: 'best', loss: 0 },
			{ grade: 'blunder', loss: 45 },
			{ grade: 'best', loss: 0 }
		],
		accuracy: { white: 40, black: 100 },
		counts: { white: { best: 0, excellent: 0, good: 1, inaccuracy: 0, mistake: 0, blunder: 1 }, black: { best: 2, excellent: 0, good: 0, inaccuracy: 0, mistake: 0, blunder: 0 } }
	};
	const san = ['f3', 'e5', 'g4', 'Qh4#'];
	const same = (s: string) => s;
	assert.match(moveComment(analysis, san, 0, same), /Ausgangsstellung|Starting position/);
	assert.match(moveComment(analysis, san, 2, same), /e5/);
	assert.match(moveComment(analysis, san, 3, same), /g4.*a3/);
});
