/**
 * The game review in the browser: what the server's Stockfish review means for the page (texts,
 * symbols and colours of the grades, the evaluation as text, the eval bar and graph). The numbers
 * themselves come from the server (app/api/chessanalysis.py).
 */

import { texts, tr } from '../../i18n.ts';
import type { Color } from './types.ts';

export const GRADES = ['best', 'excellent', 'good', 'inaccuracy', 'mistake', 'blunder'] as const;
export type Grade = (typeof GRADES)[number];

export interface PositionEval {
	/** centipawns from White's view; a mate counts as ±100000 */
	cp: number;
	/** moves to mate from White's view (negative: Black mates), 0: mate on the board */
	mate: number | null;
	best: string | null;
	bestSan: string | null;
}

export interface Analysis {
	version: number;
	depth: number;
	/** one per position: the start, then after every move */
	positions: PositionEval[];
	moves: { grade: Grade; loss: number }[];
	accuracy: Record<Color, number | null>;
	counts: Record<Color, Record<Grade, number>>;
}

export const GRADE_NAMES: Record<Grade, string> = texts({
	best: ['Bester Zug', 'Best move'],
	excellent: ['Exzellent', 'Excellent'],
	good: ['Gut', 'Good'],
	inaccuracy: ['Ungenauigkeit', 'Inaccuracy'],
	mistake: ['Fehler', 'Mistake'],
	blunder: ['Patzer', 'Blunder']
});

/** the short sign on the board and in the move list */
export const GRADE_SIGNS: Record<Grade, string> = {
	best: '★',
	excellent: '!',
	good: '✓',
	inaccuracy: '?!',
	mistake: '?',
	blunder: '??'
};

/** White's winning chance in percent (the same formula as the server). */
export function winChance(cp: number): number {
	const c = Math.max(-100_000, Math.min(100_000, cp));
	return 50 + 50 * (2 / (1 + Math.exp(-0.00368208 * c)) - 1);
}

/** The evaluation as players write it: +1.3, −0.4, M3 (White mates in 3), −M2, 1-0 on the board. */
export function evalText(p: Pick<PositionEval, 'cp' | 'mate'>): string {
	if (p.mate === 0) return p.cp > 0 ? '1-0' : '0-1';
	if (p.mate !== null) return `${p.mate > 0 ? '' : '−'}M${Math.abs(p.mate)}`;
	const pawns = Math.abs(p.cp) / 100;
	if (pawns < 0.05) return '0.0';
	return `${p.cp > 0 ? '+' : '−'}${pawns.toFixed(1)}`;
}

/** How much of the eval bar is White's, 0–100: by the winning chance, a mate fills it. */
export function whiteShare(p: Pick<PositionEval, 'cp' | 'mate'>): number {
	if (p.mate !== null) return p.cp > 0 ? 100 : 0;
	return Math.round(winChance(p.cp) * 10) / 10;
}

/** The eval graph as one SVG path (an area under White's winning chance), `width` × 100 units. */
export function graphPath(positions: Pick<PositionEval, 'cp' | 'mate'>[], width: number): string {
	if (positions.length < 2) return '';
	const step = width / (positions.length - 1);
	const ys = positions.map((p) => 100 - whiteShare(p));
	const line = ys.map((y, i) => `${i ? 'L' : 'M'}${+(i * step).toFixed(2)} ${+y.toFixed(2)}`).join('');
	return `${line}L${width} 100L0 100Z`;
}

/** One sentence about the move that led to `ply` (1 = after White's first move). */
export function moveComment(analysis: Analysis, san: string[], ply: number, show: (san: string) => string): string {
	if (ply === 0) return tr('Ausgangsstellung. Spring mit den Pfeiltasten durch die Partie.', 'Starting position. Step through the game with the arrow keys.');
	const move = analysis.moves[ply - 1];
	const before = analysis.positions[ply - 1];
	const name = GRADE_NAMES[move.grade];
	const played = show(san[ply - 1]);
	if (move.grade === 'best') return tr(`${played} ist der beste Zug.`, `${played} is the best move.`);
	const better = before.bestSan ? show(before.bestSan) : null;
	if (move.grade === 'excellent' || move.grade === 'good' || !better) return `${played}: ${name}.`;
	return tr(`${played} ist ein${move.grade === 'inaccuracy' ? 'e' : ''} ${name}. Besser war ${better}.`, `${played} is ${move.grade === 'inaccuracy' ? 'an' : 'a'} ${name.toLowerCase()}. ${better} was better.`);
}

export const analysisHref = (game: string) => `/games/chess/analysis/?game=${encodeURIComponent(game)}`;

/** the colours of the grades (the sign on the board, the move list, the summary) */
export const GRADE_COLORS: Record<Grade, string> = {
	best: '#5fa83a',
	excellent: '#3f9f8f',
	good: '#7a9a63',
	inaccuracy: '#e2b23a',
	mistake: '#e07d2c',
	blunder: '#cf3b30'
};
