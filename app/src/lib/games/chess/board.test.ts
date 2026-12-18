import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
	arrowShape,
	squareCenter,
	applyUci,
	captured,
	clockText,
	germanSan,
	kingSquare,
	moveFor,
	outcomeFor,
	parseFen,
	pieceLabel,
	positions,
	resultText,
	squareIndex,
	squareName,
	START_FEN,
	targetsBySquare,
	timeLabel,
	type Board
} from './board.ts';
import { PIECE_SIZE, PIECE_TYPES, parts } from './pieces.ts';

/** The board part of a FEN, for comparing with python-chess. */
function fen(board: Board): string {
	const rows: string[] = [];
	for (let rank = 7; rank >= 0; rank--) {
		let row = '';
		let empty = 0;
		for (let file = 0; file < 8; file++) {
			const piece = board[rank * 8 + file];
			if (!piece) empty++;
			else {
				row += (empty || '') + piece;
				empty = 0;
			}
		}
		rows.push(row + (empty || ''));
	}
	return rows.join('/');
}

test('squares', () => {
	assert.equal(squareName(0), 'a1');
	assert.equal(squareName(63), 'h8');
	assert.equal(squareIndex('e4'), 28);
});

test('reading a position', () => {
	const board = parseFen(START_FEN);
	assert.equal(fen(board), 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR');
	assert.equal(board[squareIndex('e1')], 'K');
	assert.equal(kingSquare(board, 'black'), squareIndex('e8'));
});

test('replaying moves: castling both ways, en passant, promotion and underpromotion', () => {
	// checked against python-chess
	const moves =
		'e2e4 d7d5 e4e5 f7f5 e5f6 g8f6 g1f3 c8g4 f1e2 b8c6 e1g1 d8d6 d2d4 e8c8 c2c4 h7h5 c4c5 h5h4 c5d6 h4h3 d6e7 h3g2 e7d8q c8d8 a2a3 g2f1n'.split(
			' '
		);
	const all = positions(moves);
	assert.equal(all.length, moves.length + 1);
	assert.equal(fen(all[5]), 'rnbqkbnr/ppp1p1pp/5P2/3p4/8/8/PPPP1PPP/RNBQKBNR'); // f5 pawn taken en passant
	assert.equal(all[5][squareIndex('f5')], '');
	assert.equal(fen(all.at(-1)!), '3k1b1r/ppp3p1/2n2n2/3p4/3P2b1/P4N2/1P2BP1P/RNBQ1nK1');
});

test('one move on its own', () => {
	const board = applyUci(parseFen(START_FEN), 'g1f3');
	assert.equal(board[squareIndex('f3')], 'N');
	assert.equal(board[squareIndex('g1')], '');
});

test('legal moves per square and promotions', () => {
	const legal = ['e2e4', 'e2e3', 'g1f3', 'b7a8q', 'b7a8r', 'b7a8b', 'b7a8n'];
	const map = targetsBySquare(legal);
	assert.deepEqual([...map.get(squareIndex('e2'))!].sort(), [squareIndex('e3'), squareIndex('e4')].sort());
	assert.equal(moveFor(legal, squareIndex('e2'), squareIndex('e4')), 'e2e4');
	assert.equal(moveFor(legal, squareIndex('b7'), squareIndex('a8')), 'promote');
	assert.equal(moveFor(legal, squareIndex('e2'), squareIndex('e5')), null);
});

test('captured pieces and material', () => {
	const board = parseFen('rnb1kbnr/pppppppp/8/8/8/8/PPPP1PPP/RNBQKBNR w KQkq - 0 1'); // black lost the queen, white a pawn
	assert.deepEqual(captured(board, 'white'), { pieces: ['q'], lead: 8 });
	assert.deepEqual(captured(board, 'black'), { pieces: ['P'], lead: -8 });
});

test('German notation and names', () => {
	assert.equal(germanSan('Nf3'), 'Sf3');
	assert.equal(germanSan('exd8=Q+'), 'exd8=D+');
	assert.equal(germanSan('Bxb5'), 'Lxb5');
	assert.equal(germanSan('O-O-O'), 'O-O-O');
	assert.equal(pieceLabel('Q'), 'weiße Dame');
	assert.equal(pieceLabel('n'), 'schwarzer Springer');
});

test('results', () => {
	const sides = { white: { name: 'Anna' }, black: { name: 'Ben' } } as never as { white: { name: string }; black: { name: string } };
	const game = (result: string | null, reason: string, status = 'finished') => ({ status, result, reason, ...sides }) as never;
	assert.deepEqual(resultText(game('0-1', 'checkmate')), { title: 'Ben gewinnt', reason: 'Schachmatt' });
	assert.equal(resultText(game('1/2-1/2', 'repetition')).title, 'Remis');
	assert.equal(resultText(game(null, 'first-move', 'aborted')).title, 'Partie abgebrochen');
	assert.equal(outcomeFor('1-0', 'black'), 'loss');
	assert.equal(outcomeFor('1/2-1/2', 'white'), 'draw');
	assert.equal(outcomeFor(null, 'white'), null);
});

test('clocks and time controls', () => {
	assert.equal(clockText(600_000), '10:00');
	assert.equal(clockText(61_001), '1:02');
	assert.equal(clockText(9_340), '0:09.3');
	assert.equal(clockText(-5), '0:00.0');
	assert.equal(clockText(3_600_000), '1:00:00');
	assert.equal(timeLabel('3+2'), '3 + 2 · Blitz');
	assert.equal(timeLabel('10+5'), '10 + 5 · Schnellschach');
	assert.equal(timeLabel('1+0'), '1 + 0 · Bullet');
	assert.equal(timeLabel('30+0'), '30 + 0 · Langpartie');
	assert.equal(timeLabel('none'), 'Ohne Uhr');
});

test('every piece has a body and stays inside its square', () => {
	for (const type of PIECE_TYPES) {
		const list = parts(type);
		assert.ok(list.some((p) => p.kind === 'body'), type);
		assert.deepEqual(parts(type.toUpperCase()), list, type);
		for (const { d } of list) {
			const numbers = (d.match(/-?\d+(\.\d+)?/g) ?? []).map(Number);
			for (const n of numbers) assert.ok(n >= 0 && n <= PIECE_SIZE, `${type}: ${n}`);
		}
	}
});

test('drawn arrows: straight, bent for a knight, turned with the board', () => {
	const e2 = squareIndex('e2');
	const e4 = squareIndex('e4');
	assert.deepEqual(squareCenter(e2, 'white'), [4.5, 6.5]);
	assert.deepEqual(squareCenter(e2, 'black'), [3.5, 1.5]);
	// e2–e4: straight up, the tip in the middle of e4
	const up = arrowShape(e2, e4, 'white');
	assert.equal(up.line.length, 2);
	assert.deepEqual(up.head[0], [4.5, 4.5]);
	assert.deepEqual(up.line[0], [4.5, 6.25]);
	assert.deepEqual(up.line[1], [4.5, 4.95]);
	// g1–f3: up two first, then one to the left
	const jump = arrowShape(squareIndex('g1'), squareIndex('f3'), 'white');
	assert.equal(jump.line.length, 3);
	assert.deepEqual(jump.line[1], [6.5, 5.5]);
	assert.deepEqual(jump.head[0], [5.5, 5.5]);
	// seen from black the same arrow points down
	assert.deepEqual(arrowShape(e2, e4, 'black').head[0], [3.5, 3.5]);
});
