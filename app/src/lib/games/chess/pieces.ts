/**
 * Pixel chess pieces, drawn for this site (no icon set to license): the chunky Staunton shapes of
 * modern chess sites, as 32 × 32 pixel art in the site's Minecraft style. Each piece is a list of
 * simple shapes (polygons, ellipses, rectangles) on that grid; they are rasterised once into pixels
 * and shaded the same way for all pieces: a dark outline around the piece and between its parts
 * (collar, crown, base), light on the left of every part, shade on its right.
 */

export const SPRITE_SIZE = 32;
export const PIECE_TYPES = ['k', 'q', 'r', 'b', 'n', 'p'] as const;

type Shape =
	| { poly: [number, number][] }
	| { ellipse: [number, number, number, number] } // cx, cy, rx, ry
	| { rect: [number, number, number, number] }; // x0, y0, x1, y1

/** inner lines drawn over the parts: from, to (pixel centres) */
type Line = [number, number, number, number];

interface Design {
	parts: Shape[];
	/** parts with a line along their lower edge where they sit on an earlier part */
	seams: number[];
	lines?: Line[];
	dots?: [number, number][];
}

const poly = (...points: [number, number][]): Shape => ({ poly: points });
const ellipse = (cx: number, cy: number, rx: number, ry = rx): Shape => ({ ellipse: [cx, cy, rx, ry] });
const rect = (x0: number, y0: number, x1: number, y1: number): Shape => ({ rect: [x0, y0, x1, y1] });

// the plinth: a wide foot and a narrower step on it
const BASE = [rect(5, 26, 27, 29.5), rect(7.5, 23.5, 24.5, 26)];
// the flared foot of king and queen with its collar
const SKIRT = [poly([12.5, 18.5], [19.5, 18.5], [23, 23.5], [9, 23.5]), ellipse(16, 18.5, 7.5, 1.9)];

export const DESIGNS: Record<string, Design> = {
	p: {
		parts: [rect(6.5, 26, 25.5, 29.5), rect(8.5, 23.5, 23.5, 26), poly([13, 15.5], [19, 15.5], [22.5, 23.5], [9.5, 23.5]), ellipse(16, 15.8, 6.8, 2), ellipse(16, 9.6, 5.6)],
		seams: [1, 2, 3, 4]
	},
	r: {
		parts: [
			...BASE,
			poly([10, 12.5], [22, 12.5], [23.5, 23.5], [8.5, 23.5]),
			rect(7.5, 10, 24.5, 12.5),
			poly([7, 3.5], [11.5, 3.5], [11.5, 6], [13.8, 6], [13.8, 3.5], [18.2, 3.5], [18.2, 6], [20.5, 6], [20.5, 3.5], [25, 3.5], [25, 10], [7, 10])
		],
		seams: [1, 2, 3, 4],
		lines: [[10, 19, 22, 19]]
	},
	b: {
		parts: [
			...BASE,
			poly([13, 17.5], [19, 17.5], [22.5, 23.5], [9.5, 23.5]),
			ellipse(16, 17.5, 7, 1.9),
			ellipse(16, 10.8, 5.8, 5.6),
			poly([11.2, 8.6], [20.8, 8.6], [16, 3.8]),
			ellipse(16, 3.6, 2)
		],
		seams: [1, 2, 3, 4, 6],
		lines: [[18, 7, 15, 11]]
	},
	n: {
		parts: [
			...BASE,
			poly(
				[9.5, 23.5],
				[10.5, 20],
				[13.5, 17.2],
				[10.5, 16.6],
				[7.4, 17.2],
				[5.2, 15.8],
				[5.6, 13.4],
				[9.8, 9],
				[12.4, 6.6],
				[14.6, 5.6],
				[15.8, 2.4],
				[17.6, 5.2],
				[21, 6.4],
				[23.8, 10],
				[25, 15],
				[24.4, 19.6],
				[23.6, 23.5]
			)
		],
		seams: [1, 2],
		lines: [[19, 7.5, 22.5, 14]],
		dots: [
			[13, 9.5],
			[7, 15]
		]
	},
	q: {
		parts: [
			...BASE,
			...SKIRT,
			poly([10, 17.5], [6.4, 8.2], [11.2, 11.6], [11.8, 5.6], [14.6, 10.6], [16, 4.2], [17.4, 10.6], [20.2, 5.6], [20.8, 11.6], [25.6, 8.2], [22, 17.5]),
			ellipse(6.9, 7.4, 1.6),
			ellipse(12, 5.3, 1.6),
			ellipse(16, 3.8, 1.7),
			ellipse(20, 5.3, 1.6),
			ellipse(25.1, 7.4, 1.6)
		],
		seams: [1, 2, 3, 4]
	},
	k: {
		parts: [
			...BASE,
			...SKIRT,
			poly([9.6, 17.5], [7.8, 13.6], [8.8, 10.8], [12.2, 9.8], [15, 11.8], [16, 9.8], [17, 11.8], [19.8, 9.8], [23.2, 10.8], [24.2, 13.6], [22.4, 17.5]),
			rect(14.8, 1.8, 17.2, 10.2),
			rect(12.6, 3.8, 19.4, 6.2)
		],
		seams: [1, 2, 3, 4, 5],
		lines: [[10, 15, 22, 15]]
	}
};

function inside(shape: Shape, x: number, y: number): boolean {
	if ('rect' in shape) {
		const [x0, y0, x1, y1] = shape.rect;
		return x >= x0 && x < x1 && y >= y0 && y < y1;
	}
	if ('ellipse' in shape) {
		const [cx, cy, rx, ry] = shape.ellipse;
		return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1;
	}
	let hit = false;
	const p = shape.poly;
	for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
		const [xi, yi] = p[i];
		const [xj, yj] = p[j];
		if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) hit = !hit;
	}
	return hit;
}

/** pixel letters: '.' empty, 'o' outline, 'h' light, 'f' fill, 's' shade */
export function rasterise(design: Design): string[] {
	const N = SPRITE_SIZE;
	// which part covers a pixel (the last one wins), sampled 4 × 4 per pixel
	const part: number[] = new Array(N * N).fill(-1);
	for (let y = 0; y < N; y++) {
		for (let x = 0; x < N; x++) {
			const votes = new Map<number, number>();
			for (let sy = 0; sy < 4; sy++) {
				for (let sx = 0; sx < 4; sx++) {
					const px = x + (sx + 0.5) / 4;
					const py = y + (sy + 0.5) / 4;
					for (let k = design.parts.length - 1; k >= 0; k--) {
						if (inside(design.parts[k], px, py)) {
							votes.set(k, (votes.get(k) ?? 0) + 1);
							break;
						}
					}
				}
			}
			let total = 0;
			let best = -1;
			let bestVotes = 0;
			for (const [k, v] of votes) {
				total += v;
				if (v > bestVotes || (v === bestVotes && k > best)) [best, bestVotes] = [k, v];
			}
			if (total >= 8) part[y * N + x] = best;
		}
	}
	const at = (x: number, y: number) => (x < 0 || y < 0 || x >= N || y >= N ? -1 : part[y * N + x]);
	const grid: string[][] = Array.from({ length: N }, () => new Array(N).fill('.'));
	for (let y = 0; y < N; y++) {
		for (let x = 0; x < N; x++) {
			const k = at(x, y);
			if (k < 0) {
				// the outline: every empty pixel next to the piece (corners included)
				let edge = false;
				for (let dy = -1; dy <= 1 && !edge; dy++) for (let dx = -1; dx <= 1 && !edge; dx++) edge = at(x + dx, y + dy) >= 0;
				if (edge) grid[y][x] = 'o';
				continue;
			}
			// a seam: the lower edge of a part where it sits on an earlier one
			const below = at(x, y + 1);
			if (design.seams.includes(k) && below >= 0 && below < k) {
				grid[y][x] = 'o';
				continue;
			}
			// light from the left: where in its row of this part the pixel is
			let x0 = x;
			let x1 = x;
			while (at(x0 - 1, y) === k) x0--;
			while (at(x1 + 1, y) === k) x1++;
			const t = x1 === x0 ? 0.5 : (x - x0) / (x1 - x0);
			grid[y][x] = x1 - x0 >= 3 && t <= 0.2 ? 'h' : x1 - x0 >= 2 && t >= 0.68 ? 's' : 'f';
		}
	}
	const set = (x: number, y: number) => {
		if (grid[y]?.[x] && grid[y][x] !== '.' && grid[y][x] !== 'o') grid[y][x] = 'o';
	};
	for (const [x0, y0, x1, y1] of design.lines ?? []) {
		const steps = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0));
		for (let i = 0; i <= steps; i++) set(Math.round(x0 + ((x1 - x0) * i) / steps), Math.round(y0 + ((y1 - y0) * i) / steps));
	}
	for (const [x, y] of design.dots ?? []) set(x, y);
	return grid.map((row) => row.join(''));
}

export interface Sprite {
	/** path data per layer: outline, fill, shade, light */
	o: string;
	f: string;
	s: string;
	h: string;
}

/** Pixel rows as path data, runs of one colour joined into one rectangle. */
function paths(rows: string[]): Sprite {
	const layers: Record<keyof Sprite, string[]> = { o: [], f: [], s: [], h: [] };
	rows.forEach((row, y) => {
		let x = 0;
		while (x < row.length) {
			const c = row[x] as keyof Sprite | '.';
			let end = x + 1;
			while (end < row.length && row[end] === c) end++;
			if (c !== '.') layers[c].push(`M${x} ${y}h${end - x}v1h${x - end}z`);
			x = end;
		}
	});
	return { o: layers.o.join(''), f: layers.f.join(''), s: layers.s.join(''), h: layers.h.join('') };
}

export const PIXELS: Record<string, string[]> = Object.fromEntries(PIECE_TYPES.map((type) => [type, rasterise(DESIGNS[type])]));
const SPRITES = Object.fromEntries(PIECE_TYPES.map((type) => [type, paths(PIXELS[type])])) as Record<string, Sprite>;

export const sprite = (type: string): Sprite => SPRITES[type.toLowerCase()];
