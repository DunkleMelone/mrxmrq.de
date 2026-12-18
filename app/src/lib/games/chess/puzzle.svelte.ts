/**
 * One chess puzzle on the board, shared by the puzzle modes (daily, rated, Rush, classics). It
 * plays the opponent's first move, puts the solver's move on the board at once, asks the server
 * (`send`) and shows its answer: a right move brings the opponent's reply, a wrong one goes back
 * (when the mode lets the solver try again) or stays, a solved puzzle stays as it is. The browser
 * still decides nothing about the rules: legal moves and replies come from the server.
 */

import { tr } from '$lib/i18n';
import { applyUci, germanSan, kingSquare, parseFen, PIECE_NAMES, squareIndex, type Board } from './board';
import { sounds } from './sounds';
import type { Color, PositionView } from './types';

export interface PuzzleView {
	id: string | number;
	rating?: number | null;
	themes?: string[];
	/** the position before the opponent's first move (pool puzzles) */
	fen?: string;
	setup?: { uci: string; san: string } | null;
	color: Color;
	/** solving moves in the puzzle */
	moves?: number;
	/** moves already on the board (SAN, the opponent's first move not included) */
	played?: string[];
	position: PositionView;
}

export interface MoveOutcome {
	status: 'right' | 'wrong' | 'solved';
	san: string;
	reply?: { uci: string; san: string };
	position: PositionView;
}

export interface PlayedMove {
	san: string;
	mine: boolean;
	wrong?: boolean;
}

const squares = (uci: string): [number, number] => [squareIndex(uci.slice(0, 2)), squareIndex(uci.slice(2, 4))];

export function moveSound(san: string) {
	if (san.includes('+') || san.includes('#')) sounds.check();
	else if (san.includes('x')) sounds.capture();
	else sounds.move();
}

export class PuzzlePlay {
	board = $state<Board>([]);
	lastMove = $state<[number, number] | null>(null);
	position = $state<PositionView | null>(null);
	color = $state<Color>('white');
	moves = $state<PlayedMove[]>([]);
	/** a move or an animation is on its way: nothing to move */
	busy = $state(false);
	done = $state(false);
	/** a square to mark (the hint) */
	hint = $state<number | null>(null);
	private timers: ReturnType<typeof setTimeout>[] = [];
	private generation = 0;

	get legal(): string[] {
		return !this.busy && !this.done && this.position ? this.position.legal : [];
	}

	get check(): number | null {
		return this.position?.check ? kingSquare(this.board, this.position.turn) : null;
	}

	private later(ms: number, fn: () => void) {
		const generation = this.generation;
		this.timers.push(
			setTimeout(() => {
				if (generation === this.generation) fn();
			}, ms)
		);
	}

	stop() {
		this.timers.forEach(clearTimeout);
		this.timers = [];
		this.generation++;
	}

	/** A new puzzle: the opponent's first move is played after a moment (`animate`). */
	load(view: PuzzleView, animate = true) {
		this.stop();
		this.color = view.color;
		this.done = false;
		this.hint = null;
		this.position = view.position;
		const played = (view.played ?? []).map((san, i) => ({ san, mine: i % 2 === 0 }));
		if (view.setup && view.fen && animate && !played.length) {
			this.board = parseFen(view.fen);
			this.lastMove = null;
			this.moves = [];
			this.busy = true;
			this.later(450, () => {
				this.board = applyUci(this.board, view.setup!.uci);
				this.lastMove = squares(view.setup!.uci);
				this.moves = [{ san: view.setup!.san, mine: false }];
				moveSound(view.setup!.san);
				this.busy = false;
			});
		} else {
			this.board = parseFen(view.position.fen);
			const last = view.position.uci.at(-1);
			this.lastMove = last ? squares(last) : null;
			this.moves = [...(view.setup ? [{ san: view.setup.san, mine: false }] : []), ...played];
			this.busy = false;
		}
	}

	/**
	 * The solver's move: on the board at once, then the server's answer. `retry`: a wrong move goes
	 * back and the solver tries again; otherwise it stays and the puzzle is over.
	 */
	async play(uci: string, send: (uci: string) => Promise<MoveOutcome>, retry: boolean): Promise<MoveOutcome> {
		const before = { board: this.board, lastMove: this.lastMove };
		this.busy = true;
		this.hint = null;
		this.board = applyUci(this.board, uci);
		this.lastMove = squares(uci);
		let outcome: MoveOutcome;
		try {
			outcome = await send(uci);
		} catch (err) {
			Object.assign(this, before);
			this.busy = false;
			throw err;
		}
		moveSound(outcome.san);
		if (outcome.status === 'wrong') {
			if (retry) {
				this.later(650, () => {
					Object.assign(this, before);
					this.position = outcome.position;
					this.busy = false;
				});
			} else {
				this.moves = [...this.moves, { san: outcome.san, mine: true, wrong: true }];
				this.done = true;
				this.busy = false;
			}
			return outcome;
		}
		this.moves = [...this.moves, { san: outcome.san, mine: true }];
		if (outcome.status === 'solved') {
			this.position = outcome.position;
			this.done = true;
			this.busy = false;
			return outcome;
		}
		const reply = outcome.reply!;
		this.later(400, () => {
			this.board = applyUci(this.board, reply.uci);
			this.lastMove = squares(reply.uci);
			this.moves = [...this.moves, { san: reply.san, mine: false }];
			this.position = outcome.position;
			moveSound(reply.san);
			this.busy = false;
		});
		return outcome;
	}

	/** Plays a line from the position to solve (the solution), one move after another. */
	showLine(start: PuzzleView, line: string[], san: string[], every = 700) {
		this.load(start, false);
		this.done = true;
		this.busy = true;
		line.forEach((uci, i) =>
			this.later(every * (i + 1), () => {
				this.board = applyUci(this.board, uci);
				this.lastMove = squares(uci);
				this.moves = [...this.moves, { san: san[i], mine: i % 2 === 0 }];
				moveSound(san[i]);
				if (i === line.length - 1) this.busy = false;
			})
		);
	}

	/** "Zieh mit dem Springer von g5." */
	hintText(square: string): string {
		this.hint = squareIndex(square);
		const type = this.board[squareIndex(square)]?.toLowerCase() ?? 'p';
		return tr(`Zieh mit ${type === 'q' ? 'der' : 'dem'} ${PIECE_NAMES[type]} von ${square}.`, `Move the ${PIECE_NAMES[type]} on ${square}.`);
	}
}

/** Moves with numbers, counted from the first move on the board: "12… Txe1 13. Dxe1". */
export function numberedMoves(moves: PlayedMove[], firstFen: string | undefined): { text: string; mine: boolean; wrong?: boolean }[] {
	const parts = (firstFen ?? '').split(' ');
	let white = parts[1] !== 'b';
	let n = Number(parts[5]) || 1;
	return moves.map((m, i) => {
		const prefix = white ? `${n}. ` : i === 0 ? `${n}… ` : '';
		const out = { text: prefix + germanSan(m.san), mine: m.mine, wrong: m.wrong };
		if (!white) n++;
		white = !white;
		return out;
	});
}

/** German and English names of the Lichess puzzle themes shown with a puzzle. */
const THEMES: Record<string, [string, string]> = {
	mate: ['Matt', 'Mate'],
	mateIn1: ['Matt in 1', 'Mate in 1'],
	mateIn2: ['Matt in 2', 'Mate in 2'],
	mateIn3: ['Matt in 3', 'Mate in 3'],
	mateIn4: ['Matt in 4', 'Mate in 4'],
	fork: ['Gabel', 'Fork'],
	pin: ['Fesselung', 'Pin'],
	skewer: ['Spieß', 'Skewer'],
	sacrifice: ['Opfer', 'Sacrifice'],
	discoveredAttack: ['Abzugsangriff', 'Discovered attack'],
	doubleCheck: ['Doppelschach', 'Double check'],
	hangingPiece: ['Hängende Figur', 'Hanging piece'],
	backRankMate: ['Grundreihenmatt', 'Back-rank mate'],
	smotheredMate: ['Ersticktes Matt', 'Smothered mate'],
	deflection: ['Ablenkung', 'Deflection'],
	attraction: ['Hinlenkung', 'Attraction'],
	promotion: ['Umwandlung', 'Promotion'],
	trappedPiece: ['Gefangene Figur', 'Trapped piece'],
	endgame: ['Endspiel', 'Endgame'],
	middlegame: ['Mittelspiel', 'Middlegame'],
	opening: ['Eröffnung', 'Opening'],
	crushing: ['Vernichtend', 'Crushing'],
	advantage: ['Vorteil', 'Advantage'],
	defensiveMove: ['Verteidigung', 'Defensive move'],
	quietMove: ['Stiller Zug', 'Quiet move'],
	zugzwang: ['Zugzwang', 'Zugzwang'],
	interference: ['Unterbrechung', 'Interference'],
	intermezzo: ['Zwischenzug', 'Intermezzo'],
	xRayAttack: ['Röntgenangriff', 'X-ray attack'],
	exposedKing: ['Ungeschützter König', 'Exposed king'],
	kingsideAttack: ['Königsangriff', 'Kingside attack'],
	enPassant: ['En passant', 'En passant'],
	castling: ['Rochade', 'Castling'],
	underPromotion: ['Unterverwandlung', 'Underpromotion'],
	capturingDefender: ['Verteidiger schlagen', 'Capture the defender'],
	clearance: ['Räumung', 'Clearance']
};

export function themeNames(themes: string[] | undefined, max = 3): string[] {
	return (themes ?? [])
		.filter((t) => t in THEMES)
		.slice(0, max)
		.map((t) => tr(THEMES[t][0], THEMES[t][1]));
}

/** "Weiß am Zug" / "Black to move". */
export const toMove = (color: Color) => (color === 'white' ? tr('Weiß am Zug', 'White to move') : tr('Schwarz am Zug', 'Black to move'));
