import { test } from 'node:test';
import assert from 'node:assert/strict';
import { placeName, placeOf } from './path.ts';

test('tiers and levels follow the rating', () => {
	assert.equal(placeName(placeOf(0)), 'Holz I');
	assert.equal(placeName(placeOf(799)), 'Holz IV');
	assert.equal(placeName(placeOf(1000)), 'Stein III');
	assert.equal(placeName(placeOf(1250)), 'Eisen I');
	assert.equal(placeName(placeOf(2850)), 'Netherit 5');
	assert.equal(placeName(placeOf(-30)), 'Holz I');
});

test('progress to the next level', () => {
	const place = placeOf(1234);
	assert.equal(place.next, 1300);
	assert.ok(Math.abs(place.progress - 0.34) < 1e-9);
});
