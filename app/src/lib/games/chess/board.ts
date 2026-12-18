/**
 * Chess helpers for the browser. They never decide what is legal (the server sends the legal
 * moves): they read positions (FEN), replay the game's moves to browse it, and turn results and
 * moves into German text. Squares are 0 (a1) … 63 (h8), as in python-chess.
 */

import type { Color, GameView } from './types.ts';
import { i18n, texts, tr } from '../../i18n.ts';

/** One letter per square: PNBRQK white, pnbrqk black, '' empty. */
export type Board = string[];

export const START_FEN = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
const FILES = 'abcdefgh';

export const squareName = (sq: number) => `${FILES[sq % 8]}${Math.floor(sq / 8) + 1}`;
export const squareIndex = (name: string) => FILES.indexOf(name[0]) + 8 * (Number(name[1]) - 1);
export const colorOf = (piece: string): Color | null => (piece ? (piece === piece.toUpperCase() ? 'white' : 'black') : null);

export function parseFen(fen: string): Board {
	const board: Board = new Array(64).fill('');
	const rows = fen.split(' ')[0].split('/');
	rows.forEach((row, i) => {
		const rank = 7 - i;
		let file = 0;
		for (const ch of row) {
			if (/\d/.test(ch)) file += Number(ch);
			else board[rank * 8 + file++] = ch;
		}
	});
	return board;
}

/** The board after a legal move in UCI (castling moves the rook, en passant takes the pawn). */
export function applyUci(board: Board, uci: string): Board {
	const next = [...board];
	const from = squareIndex(uci.slice(0, 2));
	const to = squareIndex(uci.slice(2, 4));
	const piece = next[from];
	const white = colorOf(piece) === 'white';
	if (piece.toLowerCase() === 'k' && Math.abs((to % 8) - (from % 8)) === 2) {
		const rank = Math.floor(from / 8) * 8;
		const [rookFrom, rookTo] = to % 8 === 6 ? [rank + 7, rank + 5] : [rank, rank + 3];
		next[rookTo] = next[rookFrom];
		next[rookFrom] = '';
	}
	if (piece.toLowerCase() === 'p' && from % 8 !== to % 8 && !next[to]) {
		next[Math.floor(from / 8) * 8 + (to % 8)] = ''; // en passant
	}
	next[to] = uci[4] ? (white ? uci[4].toUpperCase() : uci[4]) : piece;
	next[from] = '';
	return next;
}

/** Every position of the game: [start, after move 1, …]. */
export function positions(moves: string[]): Board[] {
	const all = [parseFen(START_FEN)];
	for (const move of moves) all.push(applyUci(all[all.length - 1], move));
	return all;
}

/** Legal target squares per start square. */
export function targetsBySquare(legal: string[]): Map<number, Set<number>> {
	const map = new Map<number, Set<number>>();
	for (const move of legal) {
		const from = squareIndex(move.slice(0, 2));
		if (!map.has(from)) map.set(from, new Set());
		map.get(from)!.add(squareIndex(move.slice(2, 4)));
	}
	return map;
}

/** The UCI of a move from → to, or 'promote' when the pawn's new piece must be chosen first. */
export function moveFor(legal: string[], from: number, to: number): string | 'promote' | null {
	const base = squareName(from) + squareName(to);
	if (legal.includes(base)) return base;
	return legal.includes(`${base}q`) ? 'promote' : null;
}

export function kingSquare(board: Board, color: Color): number {
	return board.indexOf(color === 'white' ? 'K' : 'k');
}

const VALUES: Record<string, number> = { p: 1, n: 3, b: 3, r: 5, q: 9, k: 0 };
const FULL: Record<string, number> = { p: 8, n: 2, b: 2, r: 2, q: 1 };

/** Pieces of `color`'s opponent that `color` has taken, strongest first, and the material lead. */
export function captured(board: Board, color: Color): { pieces: string[]; lead: number } {
	const count = (c: Color) => {
		const n: Record<string, number> = { p: 0, n: 0, b: 0, r: 0, q: 0 };
		for (const piece of board) if (piece && colorOf(piece) === c && piece.toLowerCase() in n) n[piece.toLowerCase()]++;
		return n;
	};
	const theirs = count(color === 'white' ? 'black' : 'white');
	const mine = count(color);
	const pieces: string[] = [];
	for (const type of ['q', 'r', 'b', 'n', 'p']) {
		// promoted pieces can make a count go above the start: nothing taken then
		for (let i = 0; i < Math.max(0, FULL[type] - theirs[type]); i++) pieces.push(color === 'white' ? type : type.toUpperCase());
	}
	const material = (n: Record<string, number>) => Object.entries(n).reduce((sum, [t, k]) => sum + VALUES[t] * k, 0);
	return { pieces, lead: material(mine) - material(theirs) };
}

const GERMAN: Record<string, string> = { K: 'K', Q: 'D', R: 'T', B: 'L', N: 'S' };

/** SAN with German piece letters in German (König, Dame, Turm, Läufer, Springer): Nf3 → Sf3, e8=Q → e8=D; English keeps it. */
export const germanSan = (san: string) => (i18n.lang === 'en' ? san : san.replace(/[KQRBN]/g, (letter) => GERMAN[letter]));

export const PIECE_NAMES: Record<string, string> = texts({
	p: ['Bauer', 'pawn'],
	n: ['Springer', 'knight'],
	b: ['Läufer', 'bishop'],
	r: ['Turm', 'rook'],
	q: ['Dame', 'queen'],
	k: ['König', 'king']
});

export function pieceLabel(piece: string): string {
	const type = piece.toLowerCase();
	if (i18n.lang === 'en') return `${colorOf(piece)} ${PIECE_NAMES[type]}`;
	const color = colorOf(piece) === 'white' ? 'weiß' : 'schwarz';
	return `${color}${type === 'q' ? 'e' : 'er'} ${PIECE_NAMES[type]}`;
}

export const REASONS: Record<string, string> = texts({
	checkmate: ['Schachmatt', 'Checkmate'],
	stalemate: ['Patt', 'Stalemate'],
	insufficient: ['Zu wenig Material für ein Matt', 'Not enough material to mate'],
	fifty: ['50-Züge-Regel', '50-move rule'],
	repetition: ['Dreifache Stellungswiederholung', 'Threefold repetition'],
	timeout: ['Zeit abgelaufen', 'Time ran out'],
	'timeout-draw': ['Zeit abgelaufen, aber kein Matt mehr möglich', 'Time ran out, but no mate possible'],
	resign: ['Aufgegeben', 'Resigned'],
	agreement: ['Remis vereinbart', 'Draw agreed'],
	abandoned: ['Partie verlassen', 'Game abandoned'],
	noshow: ['Nicht angetreten', 'Didn’t show up'],
	aborted: ['Abgebrochen', 'Aborted'],
	'first-move': ['Erster Zug nicht rechtzeitig gemacht', 'First move not made in time'],
	idle: ['Zu lange ohne Zug', 'Too long without a move']
});

/** "Weiß gewinnt" / "Remis" / "Abgebrochen" and the reason. */
export function resultText(game: Pick<GameView, 'status' | 'result' | 'reason' | 'white' | 'black'>): { title: string; reason: string } {
	const reason = REASONS[game.reason ?? ''] ?? '';
	if (game.status === 'aborted' || !game.result)
		return { title: tr('Partie abgebrochen', 'Game aborted'), reason: game.reason === 'aborted' ? tr('Keine Wertung', 'Not rated') : reason };
	if (game.result === '1/2-1/2') return { title: tr('Remis', 'Draw'), reason };
	const winner = game.result === '1-0' ? game.white.name : game.black.name;
	return { title: tr(`${winner} gewinnt`, `${winner} wins`), reason };
}

/** The outcome for one side: 'win', 'loss', 'draw' or null (aborted). */
export function outcomeFor(result: string | null, color: Color): 'win' | 'loss' | 'draw' | null {
	if (!result) return null;
	if (result === '1/2-1/2') return 'draw';
	return (result === '1-0') === (color === 'white') ? 'win' : 'loss';
}

/** Clock text: 9:41, 0:07.3 under ten seconds, 1:02:00 above an hour. */
export function clockText(ms: number): string {
	const clamped = Math.max(0, ms);
	if (clamped < 10_000) return `0:0${Math.floor(clamped / 1000)}.${Math.floor((clamped % 1000) / 100)}`;
	const total = Math.ceil(clamped / 1000);
	const h = Math.floor(total / 3600);
	const m = Math.floor((total % 3600) / 60);
	const s = String(total % 60).padStart(2, '0');
	return h ? `${h}:${String(m).padStart(2, '0')}:${s}` : `${m}:${s}`;
}

/** "10 + 5 · Schnellschach"; the kind follows the expected length of a game (base + 40 × increment). */
export function timeLabel(key: string, kind = true): string {
	if (key === 'none') return tr('Ohne Uhr', 'No clock');
	const [minutes, inc] = key.split('+').map(Number);
	const estimate = minutes + (40 * inc) / 60;
	const name = estimate < 3 ? 'Bullet' : estimate < 8 ? 'Blitz' : estimate < 25 ? tr('Schnellschach', 'Rapid') : tr('Langpartie', 'Classical');
	return kind ? `${minutes} + ${inc} · ${name}` : `${minutes} + ${inc}`;
}

export const MODE_LABELS: Record<string, string> = texts({
	casual: ['Privat', 'Private'],
	ranked: ['Gewertet', 'Rated'],
	tournament: ['Turnier', 'Tournament']
});

/** Time controls of private lobbies and tournaments (the server checks them again). */
export const CASUAL_TIMES = ['1+0', '3+2', '5+3', '10+5', '15+10', '30+0', 'none'];
export const TOURNAMENT_TIMES = ['3+2', '5+3', '10+5', '15+10'];
const COLOR_NAMES = texts({ white: ['Weiß', 'White'], random: ['Zufall', 'Random'], black: ['Schwarz', 'Black'] });
/** the colour choices of a lobby, with their names in the current language */
export const colorChoices = () => (['white', 'random', 'black'] as const).map((key) => [key, COLOR_NAMES[key]] as const);

type Point = [number, number];

/** Where a square's middle is on the board, in squares from the top left corner as the player sees it. */
export function squareCenter(sq: number, orientation: Color): Point {
	const file = sq % 8;
	const rank = Math.floor(sq / 8);
	return orientation === 'white' ? [file + 0.5, 7.5 - rank] : [7.5 - file, rank + 0.5];
}

const round = (v: number) => Math.round(v * 1000) / 1000;

/**
 * A drawn arrow from one square to another (in squares, like `squareCenter`): the shaft as a line
 * through its corners and the head as a triangle whose tip sits in the target's middle. A knight's
 * jump bends once, the long leg first, as on the big chess sites.
 */
export function arrowShape(from: number, to: number, orientation: Color): { line: Point[]; head: Point[] } {
	const a = squareCenter(from, orientation);
	const b = squareCenter(to, orientation);
	const dx = Math.abs(b[0] - a[0]);
	const dy = Math.abs(b[1] - a[1]);
	const knight = (dx === 1 && dy === 2) || (dx === 2 && dy === 1);
	const points: Point[] = knight ? [a, dy > dx ? [a[0], b[1]] : [b[0], a[1]], b] : [a, b];

	const unit = (p: Point, q: Point): Point => {
		const len = Math.hypot(q[0] - p[0], q[1] - p[1]);
		return [(q[0] - p[0]) / len, (q[1] - p[1]) / len];
	};
	const HEAD = 0.45;
	const HALF = 0.27;
	const START = 0.25;
	const first = unit(points[0], points[1]);
	const last = unit(points[points.length - 2], b);
	const base: Point = [b[0] - last[0] * HEAD, b[1] - last[1] * HEAD];
	const line: Point[] = [[a[0] + first[0] * START, a[1] + first[1] * START], ...points.slice(1, -1), base];
	const head: Point[] = [b, [base[0] - last[1] * HALF, base[1] + last[0] * HALF], [base[0] + last[1] * HALF, base[1] - last[0] * HALF]];
	return { line: line.map(([x, y]) => [round(x), round(y)]), head: head.map(([x, y]) => [round(x), round(y)]) };
}
