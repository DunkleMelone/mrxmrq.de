/**
 * Chess pieces in the classic Staunton shapes, drawn for this site (no icon set to license): smooth
 * vector shapes on a 100 × 100 grid with a thick outline and soft shading, so they stay clear at
 * every board size. Each piece is a list of parts painted in order: `body` parts are filled and
 * outlined, `line` parts are inner lines (the bishop's slit), `dot` parts small filled marks (the
 * knight's eye).
 */

export const PIECE_SIZE = 100;
export const PIECE_TYPES = ['k', 'q', 'r', 'b', 'n', 'p'] as const;

export interface Part {
	kind: 'body' | 'line' | 'dot';
	d: string;
}

/** A circle as path data. */
const circle = (cx: number, cy: number, r: number) => `M${cx - r} ${cy}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`;
/** A flat ellipse (rings and collars) as path data. */
const ring = (cx: number, cy: number, rx: number, ry: number) => `M${cx - rx} ${cy}a${rx} ${ry} 0 1 0 ${2 * rx} 0a${rx} ${ry} 0 1 0 ${-2 * rx} 0Z`;

const body = (d: string): Part => ({ kind: 'body', d });
const line = (d: string): Part => ({ kind: 'line', d });
const dot = (d: string): Part => ({ kind: 'dot', d });

// the plinth all pieces but the pawn stand on
const BASE = [body('M22 90C22 84 25 81 30 81L70 81C75 81 78 84 78 90Z'), body('M29 81C29 78 31 76 34 76L66 76C69 76 71 78 71 81Z')];
// the flared foot of king and queen
const SKIRT = body('M37 59C37 67 31 71 29 76L71 76C69 71 63 67 63 59Z');

export const PARTS: Record<string, Part[]> = {
	k: [
		...BASE,
		SKIRT,
		body('M47 9L53 9L53 15L59 15L59 21L53 21L53 31L47 31L47 21L41 21L41 15L47 15Z'),
		body('M33 57C26 51 23 41 29 35C34 30 42 31 46 37C47 33 48 30 50 30C52 30 53 33 54 37C58 31 66 30 71 35C77 41 74 51 67 57Z'),
		line('M35 49Q50 44 65 49'),
		body(ring(50, 58, 17, 4.5))
	],
	q: [
		...BASE,
		SKIRT,
		body('M33 57L24 28L38 42L38 20L47 39L50 15L53 39L62 20L62 42L76 28L67 57Z'),
		body(circle(24, 26, 4.2)),
		body(circle(38, 18, 4.2)),
		body(circle(50, 13, 4.5)),
		body(circle(62, 18, 4.2)),
		body(circle(76, 26, 4.2)),
		line('M34 50Q50 46 66 50'),
		body(ring(50, 58, 17, 4.5))
	],
	r: [
		...BASE,
		body('M34 76L37 44L63 44L66 76Z'),
		body('M29 39L29 16L39 16L39 23L45 23L45 16L55 16L55 23L61 23L61 16L71 16L71 39Z'),
		body('M31 45L31 39L69 39L69 45Z'),
		line('M38 66L62 66')
	],
	b: [
		...BASE,
		body('M40 60C39 68 33 72 31 76L69 76C67 72 61 68 60 60Z'),
		body(circle(50, 12, 5)),
		body('M50 17C40 25 34 35 37 46C39 53 44 57 50 57C56 57 61 53 63 46C66 35 60 25 50 17Z'),
		line('M56 28L47 41'),
		body(ring(50, 59, 14, 4))
	],
	n: [
		...BASE,
		body('M32 76C33 66 38 60 44 55C38 54 33 53 29 51L23 53C18 54 14 50 16 45L29 30C33 24 39 20 46 18L50 9L55 17C67 20 74 31 74 47C74 60 71 68 70 76Z'),
		line('M57 21C65 27 69 37 69 49'),
		dot(circle(42, 31, 2.8)),
		dot(circle(21, 47, 1.7))
	],
	p: [
		body('M26 90C26 85 29 82 34 82L66 82C71 82 74 85 74 90Z'),
		body('M41 51C41 63 34 71 32 82L68 82C66 71 59 63 59 51Z'),
		body(ring(50, 51, 14, 5)),
		body(circle(50, 32, 13))
	]
};

export const parts = (type: string): Part[] => PARTS[type.toLowerCase()];
