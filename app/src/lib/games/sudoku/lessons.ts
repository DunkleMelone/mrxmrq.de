/**
 * Tutorials: for every technique a short lesson that plays on the board like a replay: the
 * position, where to look, the pattern, what follows from it, the result (and for eliminations the
 * digit it frees). The positions are fixed examples picked from `findExercise` (clear ones: few
 * candidates struck, a digit right after), so every lesson looks the same each time; the steps and
 * texts are worked out from the position, as the hints are.
 */

import { PEERS } from './logic.ts';
import type { PracticeTechnique } from './practice.ts';
import { an, candidates, cellName, digitsOf, eliminations, explain, inUnit, placements, toCells, unitName, type Step } from './trainer.ts';

type Tr = (de: string, en: string) => string;

/** the example positions: digits on the board, and for eliminations the candidates (2 base-36 characters a cell) */
export const LESSON_POSITIONS: Record<PracticeTechnique, { entries: string; notes?: string }> = {
	fullHouse: { entries: '459310607206007501178005902561200000397041250842503010603750100904130000715009063' },
	hiddenSingle: { entries: '459310607006007501178005902061200000097041250042003010603700100904130000715009063' },
	nakedSingle: { entries: '700104906090720100103090270087002491400901728219487563076040810001070640800619307' },
	pointing: {
		entries: '640027500000465000250019746924586371070943265365271984006792003000058000002034007',
		notes: '0000at3o00000079ao5datcl0000003l7baq00003o3o00000000000000000000000000003l003l000000000000000000000000000000493l000000003t0h002179910x000015777641ap000x00004h7l00'
	},
	claiming: {
		entries: '794000000200970480080042079438719000900604738600308941540230890000090004009400250',
		notes: '000000414g1g1h0z1i001d1h00001g00001g05001h0h00001h00000000000000001c0y1e000j0j000i00000000002a2a000i0000000000002p00002p00002o3o2q2u400034110x003p2p00004g2p00002s'
	},
	nakedPair: {
		entries: '040300080300094010005076943751968234693040178284030596430610800060480301000003460',
		notes: '75009u000i0j2o000i001u6a4200002o000i3l03003n00000000000000000000000000000000000i000i0000000000001t001t00000000008y00009e000i8w7k008y00009e000i00b51vci2a0i0000008w'
	},
	hiddenPair: {
		entries: '002197685050423179090568432900305210020671590015209000004706920260904050079802300',
		notes: '0c0c000000000000004g004g0000000000001t001t000000000000003s2o003s0000002o3w003o00000000003w6k0000003s005c146k453o00000l0000003l00003p0005005c005d0h0000000h00001414'
	},
	nakedTriple: {
		entries: '096054002002100900007920040051009000703065198009010250075002000008001500904583700',
		notes: '3p00005g00003o5h004c3w00001w68006c38453p0000004g4k001h3m00003m2400182s30000a000a00000000004o4o005o005c000024110000147c004s4l8d1212002w940000128c000z00000000000z0x'
	},
	xWing: {
		entries: '600030458080600123010580796000098007864000239900360000000006070046000000728010005',
		notes: '008w8y8z008x0000000o009c00208w0000000e000600000a0000000n0k0n0a00001c15000000001t282900000000282b00000a403t090l7o7p3s0q003o000b0l0000cg2a9gas3l030000007c0078841400'
	}
};

export interface Frame {
	/** short heading of the moment */
	title: string;
	caption: string;
	entries: string;
	notes: number[];
	area: Set<number>;
	marked: Set<number>;
	struck: Map<number, number> | null;
	target: number | null;
}

const bit = (d: number) => 1 << (d - 1);
const ALL = 0x1ff;
const NONE = new Set<number>();
const list = (items: string[], t: Tr) => (items.length < 2 ? items.join('') : `${items.slice(0, -1).join(', ')} ${t('und', 'and')} ${items[items.length - 1]}`);
const cap = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
const unitCells = (step: Step) => new Set(step.units.flatMap((u) => u.cells));

/** The position of a lesson and the step it is about. */
export function lessonStep(technique: PracticeTechnique) {
	const pos = LESSON_POSITIONS[technique];
	const cells = toCells(pos.entries);
	const notes = pos.notes ? Array.from({ length: 81 }, (_, i) => parseInt(pos.notes!.slice(2 * i, 2 * i + 2), 36)) : Array(81).fill(0);
	const step = pos.notes
		? (eliminations(cells, notes).next().value as Step)
		: (placements(cells, candidates(cells)).next().value as Step);
	return { cells, notes, step };
}

/** Where to look first. */
function focus(step: Step, t: Tr): string {
	const d = step.digits;
	const [u0] = step.units;
	switch (step.technique) {
		case 'fullHouse':
			return t(`Schau ${inUnit(u0, t)} und zähl die Ziffern, die schon dastehen.`, `Look ${inUnit(u0, t)} and count the digits already there.`);
		case 'hiddenSingle':
			return t(`Schau ${inUnit(u0, t)} und frag dich bei jeder fehlenden Ziffer: Wo kann sie hin? Hier bei der ${d[0]}.`, `Look ${inUnit(u0, t)} and ask for every missing digit: where can it go? Here, the ${d[0]}.`);
		case 'nakedSingle':
			return t(`Schau auf ${cellName(step.cells[0], t)} und alles, was das Feld sieht: seine Zeile, seine Spalte und seinen Block.`, `Look at ${cellName(step.cells[0], t)} and everything it sees: its row, its column and its box.`);
		case 'pointing':
			return t(`Schau ${inUnit(u0, t)} auf die ${d[0]}: In welchen Feldern kann sie dort noch stehen?`, `Look ${inUnit(u0, t)} at the ${d[0]}: which cells can it still go into?`);
		case 'claiming':
			return t(`Schau ${inUnit(u0, t)} auf die ${d[0]}: In welchen Blöcken kann sie dort noch stehen?`, `Look ${inUnit(u0, t)} at the ${d[0]}: which boxes can it still be in?`);
		case 'nakedPair':
		case 'nakedTriple':
			return t(`Schau ${inUnit(u0, t)} auf die Felder mit nur ${step.cells.length === 2 ? 'zwei' : 'zwei oder drei'} Kandidaten.`, `Look ${inUnit(u0, t)} at the cells with just ${step.cells.length === 2 ? 'two' : 'two or three'} candidates.`);
		case 'hiddenPair':
			return t(`Schau ${inUnit(u0, t)}: Welche Ziffern haben dort nur noch zwei mögliche Felder?`, `Look ${inUnit(u0, t)}: which digits have only two possible cells left there?`);
		case 'xWing': {
			const [a, b] = step.units;
			return t(`Schau, wo die ${d[0]} in ${unitName(a, t)} und ${unitName(b, t)} noch stehen kann.`, `Look where the ${d[0]} can still go in ${unitName(a, t)} and ${unitName(b, t)}.`);
		}
		default:
			return '';
	}
}

/** What makes the pattern. */
function pattern(step: Step, t: Tr): string {
	const d = step.digits;
	const cells = list(step.cells.map((i) => cellName(i, t)), t);
	const [u0, u1] = step.units;
	switch (step.technique) {
		case 'fullHouse':
			return t(`Acht Ziffern stehen schon da, es fehlt nur die ${d[0]}.`, `Eight digits are there already, only the ${d[0]} is missing.`);
		case 'hiddenSingle':
			return t(
				`Jede umrandete ${d[0]} sperrt ihre Zeile, Spalte und ihren Block. Rot durchgestrichen sind die Felder, in die die ${d[0]} deshalb nicht darf. Übrig bleibt nur ${cells}.`,
				`Every outlined ${d[0]} blocks its row, column and box. Struck in red are the cells the ${d[0]} therefore can’t go into. Only ${cells} is left.`
			);
		case 'nakedSingle':
			return t(
				`Rot durchgestrichen sind die Ziffern, die ${cells} schon in seiner Zeile, Spalte oder seinem Block sieht. Es bleibt nur die ${d[0]}.`,
				`Struck in red are the digits ${cells} already sees in its row, column or box. Only the ${d[0]} is left.`
			);
		case 'pointing':
		case 'claiming':
			return t(
				`${cap(inUnit(u0, t))} kann die ${d[0]} nur in ${cells} stehen, und die liegen alle ${inUnit(u1, t)}.`,
				`${cap(inUnit(u0, t))} the ${d[0]} can only be in ${cells}, and they all lie ${inUnit(u1, t)}.`
			);
		case 'nakedPair':
			return t(`${cells} haben beide nur die Kandidaten ${list(d.map(String), t)}.`, `${cells} both have only the candidates ${list(d.map(String), t)}.`);
		case 'nakedTriple':
			return t(`${cells} haben zusammen nur die Kandidaten ${list(d.map(String), t)}.`, `${cells} have only the candidates ${list(d.map(String), t)} between them.`);
		case 'hiddenPair':
			return t(`Die ${d[0]} und die ${d[1]} passen ${inUnit(u0, t)} nur in ${cells}, in dieselben zwei Felder.`, `The ${d[0]} and the ${d[1]} fit ${inUnit(u0, t)} only into ${cells}, the same two cells.`);
		case 'xWing':
			return t(`In beiden Linien bleiben für die ${d[0]} nur ${cells}. Die vier Felder bilden ein Rechteck.`, `In both lines only ${cells} are left for the ${d[0]}. The four cells make a rectangle.`);
		default:
			return '';
	}
}

/** What follows from the pattern (the pattern itself was the frame before). */
function conclusion(step: Step, t: Tr): string {
	const d = step.digits;
	const struck = list(step.removed.map((r) => cellName(r.cell, t)), t);
	const [u0, u1] = step.units;
	const cell = step.place ? cellName(step.place.cell, t) : '';
	switch (step.technique) {
		case 'fullHouse':
			return t(`Also gehört die ${d[0]} nach ${cell}.`, `So the ${d[0]} goes into ${cell}.`);
		case 'hiddenSingle':
			return t(`${cap(inUnit(u0, t))} hat die ${d[0]} nur diesen einen Platz. Sie gehört nach ${cell}, auch wenn in dem Feld sonst noch mehr möglich wäre.`, `${cap(inUnit(u0, t))} the ${d[0]} has just this one spot. It goes into ${cell}, even if more would fit that cell otherwise.`);
		case 'nakedSingle':
			return t(`Also muss die ${d[0]} nach ${cell}.`, `So the ${d[0]} must go into ${cell}.`);
		case 'pointing':
			return t(
				`Die ${d[0]} dieses Blocks steht also sicher ${inUnit(u1, t)}. Im Rest von ${unitName(u1, t)} kann keine ${d[0]} mehr stehen, sie fällt weg aus ${struck}.`,
				`So that box’s ${d[0]} is surely ${inUnit(u1, t)}. The rest of ${unitName(u1, t)} can’t have ${an(d[0])}: it goes from ${struck}.`
			);
		case 'claiming':
			return t(
				`Der Block bekommt seine ${d[0]} also ${inUnit(u0, t)}. Seine übrigen Felder können keine ${d[0]} mehr haben, sie fällt weg aus ${struck}.`,
				`So the box gets its ${d[0]} ${inUnit(u0, t)}. Its other cells can’t have ${an(d[0])}: it goes from ${struck}.`
			);
		case 'nakedPair':
		case 'nakedTriple': {
			const pair = step.cells.length === 2;
			return t(
				`${pair ? 'Zwei Felder, zwei Ziffern' : 'Drei Felder, drei Ziffern'}: Diese Ziffern sind ${inUnit(u0, t)} vergeben. Die anderen Felder dort können sie nicht mehr haben, sie fallen weg aus ${struck}.`,
				`${pair ? 'Two cells, two digits' : 'Three cells, three digits'}: those digits are taken ${inUnit(u0, t)}. The other cells there can’t have them: they go from ${struck}.`
			);
		}
		case 'hiddenPair':
			return t(
				`Diese zwei Felder sind also für die ${d[0]} und die ${d[1]} reserviert. Alle anderen Kandidaten dort fallen weg (rot).`,
				`So those two cells are kept for the ${d[0]} and the ${d[1]}. Every other candidate there goes (red).`
			);
		case 'xWing': {
			const [, , c1, c2] = step.units;
			return t(
				`Wie es auch ausgeht: ${cap(unitName(c1, t))} und ${unitName(c2, t)} bekommen ihre ${d[0]} aus diesen vier Feldern. Sonst kann dort keine ${d[0]} stehen, sie fällt weg aus ${struck}.`,
				`Either way, ${unitName(c1, t)} and ${unitName(c2, t)} get their ${d[0]} from these four cells. Nowhere else there can have ${an(d[0])}: it goes from ${struck}.`
			);
		}
		default:
			return explain(step, t);
	}
}

/** For a hidden single: the digits that block the other cells of the unit, and those cells. */
function blockers(cells: number[], step: Step) {
	const d = step.digits[0];
	const blocked = new Map<number, number>();
	const by = new Set<number>();
	for (const i of step.units[0].cells) {
		if (cells[i] || i === step.place!.cell) continue;
		const p = PEERS[i].find((q) => cells[q] === d);
		if (p === undefined) continue;
		blocked.set(i, bit(d));
		by.add(p);
	}
	return { blocked, by };
}

/** The frames of the lesson for a technique, in order. */
export function lesson(technique: PracticeTechnique, t: Tr): Frame[] {
	const { cells, notes, step } = lessonStep(technique);
	const entries = cells.join('');
	const base = { entries, notes, area: NONE, marked: NONE, struck: null, target: null };
	const area = unitCells(step);
	const frames: Frame[] = [
		{ ...base, title: t('Ausgangslage', 'The position'), caption: intro(technique, t) },
		{ ...base, area, title: t('Wo schauen?', 'Where to look'), caption: focus(step, t) }
	];

	if (step.place) {
		const { cell, digit } = step.place;
		let marked = NONE;
		let struck: Map<number, number> | null = null;
		if (technique === 'hiddenSingle') {
			const b = blockers(cells, step);
			marked = b.by;
			struck = b.blocked;
		} else if (technique === 'nakedSingle') {
			struck = new Map([[cell, ALL & ~bit(digit)]]);
		}
		frames.push({ ...base, area, marked, struck, target: technique === 'fullHouse' ? cell : null, title: t('Das Muster', 'The pattern'), caption: pattern(step, t) });
		frames.push({ ...base, area, target: cell, title: t('Die Folgerung', 'So'), caption: conclusion(step, t) });
		const after = [...cells];
		after[cell] = digit;
		frames.push({ ...base, entries: after.join(''), target: cell, title: t('Ergebnis', 'Result'), caption: t(`Die ${digit} steht in ${cellName(cell, t)}. Jetzt beginnt die Suche von vorn, mit einer Ziffer mehr.`, `The ${digit} is in ${cellName(cell, t)}. Now the search starts over, with one more digit.`) });
		return frames;
	}

	const marked = new Set(step.cells);
	const struck = new Map(step.removed.map((r) => [r.cell, r.mask]));
	frames.push({ ...base, area, marked, title: t('Das Muster', 'The pattern'), caption: pattern(step, t) });
	frames.push({ ...base, area, marked, struck, title: t('Die Folgerung', 'So'), caption: conclusion(step, t) });
	const after = [...notes];
	for (const { cell, mask } of step.removed) after[cell] &= ~mask;
	const follow = placements(cells, after).next().value;
	frames.push({
		...base,
		notes: after,
		marked,
		title: t('Gestrichen', 'Struck'),
		caption: follow
			? t('Die Kandidaten sind weg. Das allein trägt noch keine Ziffer ein, aber schau, was sich dadurch ergibt …', 'The candidates are gone. That alone fills in nothing yet, but see what it leads to …')
			: t('Die Kandidaten sind weg. Das trägt noch keine Ziffer ein, aber es gibt weniger Möglichkeiten für den nächsten Schritt.', 'The candidates are gone. That fills in nothing yet, but there are fewer options for the next step.')
	});
	if (follow?.place) {
		const { cell, digit } = follow.place;
		frames.push({ ...base, notes: after, area: unitCells(follow), target: cell, title: t('Und weiter', 'And then'), caption: explain(follow, t) });
		const placed = [...cells];
		placed[cell] = digit;
		const placedNotes = after.map((m, i) => (i === cell ? 0 : PEERS[cell].includes(i) ? m & ~bit(digit) : m));
		frames.push({ ...base, entries: placed.join(''), notes: placedNotes, target: cell, title: t('Ergebnis', 'Result'), caption: t(`Die ${digit} steht in ${cellName(cell, t)}, dank ${techniqueWord(technique, t)}.`, `The ${digit} is in ${cellName(cell, t)}, thanks to the ${techniqueWord(technique, t)}.`) });
	}
	return frames;
}

function techniqueWord(technique: PracticeTechnique, t: Tr): string {
	const words: Record<PracticeTechnique, [string, string]> = {
		fullHouse: ['dem letzten freien Feld', 'full house'],
		hiddenSingle: ['dem versteckten Einer', 'hidden single'],
		nakedSingle: ['dem nackten Einer', 'naked single'],
		pointing: ['dem zeigenden Paar', 'pointing pair'],
		claiming: ['der Block-Linien-Reduktion', 'box/line reduction'],
		nakedPair: ['dem nackten Paar', 'naked pair'],
		hiddenPair: ['dem versteckten Paar', 'hidden pair'],
		nakedTriple: ['dem nackten Dreier', 'naked triple'],
		xWing: ['dem X-Wing', 'X-Wing']
	};
	return t(...words[technique]);
}

/** What the lesson is about, at its start. */
export function intro(technique: PracticeTechnique, t: Tr): string {
	switch (technique) {
		case 'fullHouse':
			return t('Die einfachste Technik: Fehlt einer Zeile, Spalte oder einem Block nur noch eine Ziffer, gehört sie ins letzte freie Feld.', 'The easiest technique: when a row, column or box is missing just one digit, it goes into the last empty cell.');
		case 'hiddenSingle':
			return t('Jede Zeile, Spalte und jeder Block braucht jede Ziffer einmal. Passt eine Ziffer dort nur noch an eine Stelle, gehört sie dorthin, auch wenn im Feld selbst mehr möglich wäre.', 'Every row, column and box needs every digit once. If a digit fits only one spot there, it goes there, even if more would fit that cell.');
		case 'nakedSingle':
			return t('Ein Feld sieht seine Zeile, seine Spalte und seinen Block. Stehen dort schon acht verschiedene Ziffern, bleibt für das Feld nur die neunte.', 'A cell sees its row, its column and its box. If those already hold eight different digits, only the ninth is left for the cell.');
		case 'pointing':
			return t('Ab hier arbeitest du mit Kandidaten (den kleinen Notizen). Liegen alle Kandidaten einer Ziffer in einem Block auf einer Linie, muss die Ziffer dort stehen, und auf dem Rest der Linie fällt sie weg.', 'From here on you work with candidates (the small notes). If all candidates of a digit in a box lie on one line, the digit must be there, and it goes from the rest of that line.');
		case 'claiming':
			return t('Die Umkehrung des zeigenden Paars: Liegen alle Kandidaten einer Ziffer in einer Zeile oder Spalte in einem Block, fällt die Ziffer im Rest des Blocks weg.', 'The reverse of pointing: if all candidates of a digit in a row or column lie in one box, the digit goes from the rest of that box.');
		case 'nakedPair':
			return t('Zwei Felder einer Einheit mit genau denselben zwei Kandidaten teilen sich diese beiden Ziffern. Kein anderes Feld der Einheit kann sie noch haben.', 'Two cells of a unit with exactly the same two candidates share those two digits. No other cell of the unit can have them.');
		case 'hiddenPair':
			return t('Das Gegenstück zum nackten Paar: Zwei Ziffern, die in einer Einheit nur in denselben zwei Feldern vorkommen, belegen diese Felder. Alle anderen Kandidaten dort fallen weg.', 'The counterpart of the naked pair: two digits that appear in only the same two cells of a unit take those cells. Every other candidate there goes.');
		case 'nakedTriple':
			return t('Wie das nackte Paar, nur mit drei Feldern und drei Ziffern. Nicht jedes Feld muss alle drei haben, zusammen dürfen es nur drei sein.', 'Like the naked pair, with three cells and three digits. Not every cell needs all three, but together there may be only three.');
		case 'xWing':
			return t('Hat eine Ziffer in zwei Zeilen nur noch je zwei Plätze, und zwar in denselben zwei Spalten, steht sie in diesen Spalten sicher in einer der beiden Zeilen. Überall sonst in den Spalten fällt sie weg. Genauso mit Spalten und Zeilen vertauscht.', 'If a digit has just two spots in each of two rows, in the same two columns, it is surely in one of those two rows in each column. It goes from everywhere else in those columns. The same works with rows and columns swapped.');
	}
}
