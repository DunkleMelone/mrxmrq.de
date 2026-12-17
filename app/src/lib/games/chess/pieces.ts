/**
 * Chess pieces drawn for this site (no icon set to license), in the soft, chunky Staunton shapes of
 * modern chess sites: round parts with a thick dark outline, stacked from the base up. Each piece is
 * a list of parts on a 45 × 45 grid, drawn in order, so a later part lies over an earlier one:
 *   'body' – filled and outlined (later parts cover earlier ones, which gives the seams)
 *   'line' – just a stroke in the outline colour (the bishop's cut, the knight's mane)
 *   'dot'  – filled with the outline colour (eyes, nostrils)
 */

export const PIECE_SIZE = 45;
export const PIECE_TYPES = ['k', 'q', 'r', 'b', 'n', 'p'] as const;

export type PartKind = 'body' | 'line' | 'dot';
export interface Part {
	kind: PartKind;
	d: string;
}

const n = (v: number) => +v.toFixed(2);

/** A rectangle with rounded corners. */
function rect(x0: number, y0: number, x1: number, y1: number, r = 1.2): string {
	return (
		`M${n(x0 + r)} ${y0}H${n(x1 - r)}Q${x1} ${y0} ${x1} ${n(y0 + r)}V${n(y1 - r)}Q${x1} ${y1} ${n(x1 - r)} ${y1}` +
		`H${n(x0 + r)}Q${x0} ${y1} ${x0} ${n(y1 - r)}V${n(y0 + r)}Q${x0} ${y0} ${n(x0 + r)} ${y0}Z`
	);
}

function ellipse(cx: number, cy: number, rx: number, ry = rx): string {
	return `M${n(cx - rx)} ${cy}A${rx} ${ry} 0 1 0 ${n(cx + rx)} ${cy}A${rx} ${ry} 0 1 0 ${n(cx - rx)} ${cy}Z`;
}

const body = (d: string): Part => ({ kind: 'body', d });
const line = (d: string): Part => ({ kind: 'line', d });
const dot = (d: string): Part => ({ kind: 'dot', d });

/** The wide foot every piece stands on, plus the step above it. */
const FOOT = [body(rect(11.5, 33, 33.5, 36.6, 1)), body(rect(9, 36, 36, 40.5, 1.6))];

const PARTS: Record<(typeof PIECE_TYPES)[number], Part[]> = {
	p: [
		body('M18 20.5C18 26 14.5 29.5 13 33.5H32C30.5 29.5 27 26 27 20.5Z'),
		body(rect(10.5, 33, 34.5, 37.2, 1.2)),
		body(rect(9.5, 36.4, 35.5, 40.5, 1.6)),
		body(ellipse(22.5, 20.4, 7, 2.3)),
		body(ellipse(22.5, 13.4, 5.6))
	],
	r: [
		body('M13.4 33.2L14.6 16H30.4L31.6 33.2Z'),
		...FOOT,
		body(rect(12, 13, 33, 17, 1)),
		body('M11.5 13.6V6.6Q11.5 5.8 12.3 5.8H15.7Q16.5 5.8 16.5 6.6V8.8H20.2V6.6Q20.2 5.8 21 5.8H24Q24.8 5.8 24.8 6.6V8.8H28.5V6.6Q28.5 5.8 29.3 5.8H32.7Q33.5 5.8 33.5 6.6V13.6Z')
	],
	b: [
		body('M17.5 28C17.5 30.5 15.5 31.8 14 33.4H31C29.5 31.8 27.5 30.5 27.5 28Z'),
		...FOOT,
		body(rect(14.5, 25.4, 30.5, 29, 1.4)),
		body('M22.5 9.2C15 13.5 13.2 20.5 16 25.6H29C31.8 20.5 30 13.5 22.5 9.2Z'),
		line('M27.4 13.4L20.6 21.2'),
		body(ellipse(22.5, 7.6, 2.7))
	],
	n: [
		body(
			'M14.2 33.4C14.6 30.2 16.6 28.2 18.6 25.4C17 24.6 14.6 25.6 12.8 26.6C10.8 27.6 9 26.2 9.2 24.2' +
				'C9.4 21.8 11.4 19.4 13 17.2C14.4 15.2 15.6 13.2 17.6 11.6L17 7.2L20.6 9.8' +
				'C21.4 9.6 22.4 9.5 23.4 9.6L25.6 6.4L26.8 10.6C31.6 13.2 33.8 19.4 33.4 26.2C33.2 29 32.6 31.4 32 33.4Z'
		),
		...FOOT,
		line('M26.8 12.4C29.6 16.2 30.6 21.8 29.6 28'),
		dot(ellipse(19.4, 15.6, 1.25, 1.5)),
		dot(ellipse(11.6, 23.8, 0.8, 0.9))
	],
	q: [
		body('M12.6 30L9 15.2L15.6 22L16.2 11.8L20.8 20.6L22.5 9.6L24.2 20.6L28.8 11.8L29.4 22L36 15.2L32.4 30Z'),
		...FOOT,
		body(rect(12, 28.8, 33, 33.4, 1.2)),
		body(ellipse(8.6, 13.4, 2.8)),
		body(ellipse(16.2, 9.6, 2.8)),
		body(ellipse(22.5, 7.8, 2.8)),
		body(ellipse(28.8, 9.6, 2.8)),
		body(ellipse(36.4, 13.4, 2.8))
	],
	k: [
		body('M20.8 2.4H24.2V4.8H27V8.2H24.2V16H20.8V8.2H18V4.8H20.8Z'),
		body(
			'M12.6 29.6C6.6 25.4 6.6 15.6 13.8 14.4C18 13.8 21 15.6 22.5 18.2C24 15.6 27 13.8 31.2 14.4' +
				'C38.4 15.6 38.4 25.4 32.4 29.6Z'
		),
		...FOOT,
		body(rect(12, 28.6, 33, 33.4, 1.2))
	]
};

/** The parts of a piece, white or black ('K' and 'k' look the same, only the colours differ). */
export function parts(type: string): Part[] {
	return PARTS[type.toLowerCase() as keyof typeof PARTS] ?? [];
}
