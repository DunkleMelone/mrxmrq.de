/**
 * The puzzle path: the puzzle rating as a way through six tiers of Minecraft materials, four
 * levels of 100 points each (Holz up to 800, everything below 400 is its first level; then Stein,
 * Eisen, Gold, Diamant and Netherit from 2400, which has no ceiling: its levels go on). Only drawn from the rating, nothing is stored.
 */

import { tr } from '../../i18n.ts';

export interface Tier {
	id: string;
	name: [string, string];
	/** first rating of the tier */
	from: number;
	color: string;
}

export const TIERS: Tier[] = [
	{ id: 'wood', name: ['Holz', 'Wood'], from: 400, color: '#9c6b3c' },
	{ id: 'stone', name: ['Stein', 'Stone'], from: 800, color: '#8a8a8a' },
	{ id: 'iron', name: ['Eisen', 'Iron'], from: 1200, color: '#d8d8d8' },
	{ id: 'gold', name: ['Gold', 'Gold'], from: 1600, color: '#f2c94c' },
	{ id: 'diamond', name: ['Diamant', 'Diamond'], from: 2000, color: '#4ee0d8' },
	{ id: 'netherite', name: ['Netherit', 'Netherite'], from: 2400, color: '#5b4a52' }
];

export const LEVEL = 100;
export const LEVELS_PER_TIER = 4;

export interface PathPlace {
	tier: Tier;
	tierIndex: number;
	/** 1 … 4 within the tier (Netherit counts on: 5, 6, …) */
	level: number;
	/** 0 … 1 of the way to the next level */
	progress: number;
	/** rating of the next level */
	next: number;
}

export function placeOf(rating: number): PathPlace {
	// below Holz's first level there is nothing more to climb: it counts as Holz I
	const r = Math.max(TIERS[0].from, rating);
	let tierIndex = 0;
	for (let i = 0; i < TIERS.length; i++) if (r >= TIERS[i].from) tierIndex = i;
	const tier = TIERS[tierIndex];
	const level = Math.floor((r - tier.from) / LEVEL) + 1;
	return { tier, tierIndex, level, progress: (r % LEVEL) / LEVEL, next: Math.floor(r / LEVEL) * LEVEL + LEVEL };
}

export const tierName = (tier: Tier) => tr(tier.name[0], tier.name[1]);

/** "Gold III" (roman numbers up to the fourth level, then plain numbers in Netherit). */
export function placeName(place: PathPlace): string {
	const roman = ['I', 'II', 'III', 'IV'][place.level - 1] ?? String(place.level);
	return `${tierName(place.tier)} ${roman}`;
}
