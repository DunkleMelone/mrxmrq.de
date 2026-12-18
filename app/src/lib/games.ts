import { tr } from './i18n';

/**
 * Browser games and puzzles. Every entry gets a link in the header menu, the footer and the
 * games page; `planned` ones are served as a "kommt bald" page by `routes/games/[game]`. Texts are
 * getters with both languages (see i18n.ts).
 * A finished game gets its own `routes/games/<id>/+page.svelte` and `planned: false`.
 */
export interface Game {
	/** route segment: /games/<id>/ */
	id: string;
	name: string;
	/** one line for menus and cards */
	tagline: string;
	description: string;
	/** what the first version is meant to have (shown on the placeholder page) */
	plans: string[];
	tone: string;
	/** PixelIcon name */
	icon: string;
	planned: boolean;
}

export const GAMES: Game[] = [
	{
		id: 'wordle',
		name: 'Wordle',
		get tagline() {
			return tr('Ein Wort am Tag', 'One word a day');
		},
		get description() {
			return tr('Errate das Wort mit fünf Buchstaben in sechs Versuchen, auf Englisch oder Deutsch.', 'Guess the five-letter word in six tries, in English or German.');
		},
		get plans() {
			return [tr('jeden Tag ein neues Wort', 'a new word every day'), tr('Bildschirmtastatur für Handys', 'on-screen keyboard for phones'), tr('Ergebnis ohne Spoiler teilen', 'share your result without spoilers')];
		},
		tone: 'gold',
		icon: 'tiles',
		planned: false
	},
	{
		id: 'sudoku',
		name: 'Sudoku',
		get tagline() {
			return tr('Neun mal neun Felder', 'Nine by nine cells');
		},
		get description() {
			return tr('Zahlen von 1 bis 9, jede nur einmal pro Zeile, Spalte und Block.', 'Numbers from 1 to 9, each only once per row, column and box.');
		},
		get plans() {
			return [tr('mehrere Schwierigkeitsstufen', 'several difficulty levels'), tr('Notizen für Kandidaten', 'notes for candidates'), tr('Fehler auf Wunsch markieren', 'mark mistakes if you like')];
		},
		tone: 'sky',
		icon: 'grid',
		planned: false
	},
	{
		id: 'puzzles',
		get name() {
			return tr('Logikrätsel', 'Logic puzzles');
		},
		get tagline() {
			return tr('Jeden Tag ein neues Rätsel', 'A new puzzle every day');
		},
		get description() {
			return tr('Zip: ein Pfad durch jedes Feld, die Zahlen der Reihe nach. Jeden Tag ein neues Rätsel für alle.', 'Zip: one path through every cell, the numbers in order. A new puzzle for everyone every day.');
		},
		get plans() {
			return [tr('mehrere Rätselarten', 'several kinds of puzzles'), tr('jeden Tag dasselbe Rätsel für alle', 'the same puzzle for everyone each day'), tr('Zeit und Serie im Browser', 'time and streak in the browser')];
		},
		tone: 'pink',
		icon: 'puzzle',
		planned: false
	},
	{
		id: 'pixelsweeper',
		name: 'Pixelsweeper',
		get tagline() {
			return tr('Minen finden, nicht drauftreten', 'Find the mines, don’t step on them');
		},
		get description() {
			return tr('Felder aufdecken, Minen markieren: Jede Zahl sagt, wie viele Minen daneben liegen. Jeden Tag ein Feld für alle, lösbar ohne Raten.', 'Open cells, flag mines: every number tells how many mines lie next to it. A field for everyone every day, solvable without guessing.');
		},
		get plans() {
			return [tr('Leicht, Mittel und Schwer', 'easy, medium and hard'), tr('jeden Tag dasselbe Feld für alle', 'the same field for everyone each day'), tr('der erste Klick ist nie eine Mine', 'the first click is never a mine')];
		},
		tone: 'lava',
		icon: 'mine',
		planned: false
	},
	{
		id: 'snake',
		name: 'Snake',
		get tagline() {
			return tr('Der Klassiker in Pixeln', 'The classic in pixels');
		},
		get description() {
			return tr('Äpfel fressen, länger werden und bloß nicht in den eigenen Schwanz beißen.', 'Eat apples, grow longer and whatever you do, don\'t bite your own tail.');
		},
		get plans() {
			return [tr('Steuerung mit Pfeiltasten, WASD oder Wischen', 'controls with arrow keys, WASD or swiping'), tr('wird mit jeder Länge schneller', 'gets faster with every length'), tr('Highscore bleibt im Browser', 'high score stays in the browser')];
		},
		tone: 'grass',
		icon: 'snake',
		planned: false
	},
	{
		id: 'pixel-quiz',
		name: 'Pixel-Quiz',
		get tagline() {
			return tr('Quizshow mit Buzzer', 'Quiz show with a buzzer');
		},
		get description() {
			return tr('Die Quizshow für deine Freunde: Lobby hosten, Board wählen und buzzern. Ihr redet im Discord, die Kamera ist optional.', 'The quiz show for your friends: host a lobby, pick a board and buzz. You talk on Discord, the camera is optional.');
		},
		get plans() {
			return [tr('Lobbys mit Passwort', 'lobbies with a password'), tr('eigene Boards als JSON oder ZIP', 'your own boards as JSON or ZIP'), tr('Kamerabilder der Kandidaten', 'webcam pictures of the contestants')];
		},
		tone: 'diamond',
		icon: 'bell',
		planned: false
	},
	{
		id: 'chess',
		get name() {
			return tr('Schach', 'Chess');
		},
		get tagline() {
			return tr('Gewertet, privat oder im Turnier', 'Rated, private or in a tournament');
		},
		get description() {
			return tr('Online-Schach mit Uhr: gewertete Partien mit Elo, private Lobbys für Freunde und Turniere für bis zu vier.', 'Online chess with a clock: rated games with Elo, private lobbies for friends and tournaments for up to four.');
		},
		get plans() {
			return [tr('gewertete Partien mit Elo', 'rated games with Elo'), tr('private Lobbys mit Einladungslink', 'private lobbies with an invite link'), tr('K.-o.-Turniere für 2 bis 4', 'knockout tournaments for 2 to 4'), tr('Puzzles: täglich, gewertet und Puzzle Rush', 'puzzles: daily, rated and Puzzle Rush')];
		},
		tone: 'emerald',
		icon: 'knight',
		planned: false
	},
	{
		id: 'pixel-pasch',
		name: 'Pixel-Pasch',
		get tagline() {
			return tr('Würfeln mit bis zu vier', 'Dice for up to four');
		},
		get description() {
			return tr('Fünf Würfel, drei Würfe, dreizehn Felder: Würfeln mit Freunden in einer Lobby oder im K.-o.-Turnier mit Siegertreppchen.', 'Five dice, three rolls, thirteen boxes: roll with friends in a lobby or in a knockout tournament with a podium.');
		},
		get plans() {
			return [tr('Lobbys für bis zu vier, Gäste willkommen', 'lobbies for up to four, guests welcome'), tr('K.-o.-Turniere mit Spiel um Platz 3', 'knockout tournaments with a third-place match'), tr('der Server würfelt und rechnet', 'the server rolls and counts')];
		},
		tone: 'redstone',
		icon: 'dice',
		planned: false
	},
	{
		id: 'pixel-ships',
		name: 'Pixel-Ships',
		get tagline() {
			return tr('Seeschlacht zu zweit', 'Naval battle for two');
		},
		get description() {
			return tr('Flotte aufstellen, Feld für Feld zielen, versenken. Klassisch oder mit Kommandanten, die aufklären, peilen und Salven feuern.', 'Place your fleet, aim cell by cell, sink. Classic or with commanders who scout, take bearings and fire salvos.');
		},
		get plans() {
			return [tr('klassisch oder mit drei Kommandanten', 'classic or with three commanders'), tr('Lobbys zu zweit, Gäste willkommen', 'lobbies for two, guests welcome'), tr('der Server kennt die Flotten, sonst niemand', 'only the server knows the fleets')];
		},
		tone: 'lapis',
		icon: 'boat',
		planned: false
	},
	{
		id: 'stadt-land-fluss',
		name: 'Stadt, Land, Fluss',
		get tagline() {
			return tr('Ein Buchstabe, alle Kategorien', 'One letter, every category');
		},
		get description() {
			return tr('Der Klassiker mit eigenen Kategorien: Ein Buchstabe, die Uhr läuft, und am Ende stimmt ihr gemeinsam ab, was zählt.', 'The classic with your own categories: one letter, the clock is running, and in the end you vote together on what counts.');
		},
		get plans() {
			return [tr('Vorlagen oder eigene Kategorien', 'templates or your own categories'), tr('Abstimmung mit einstellbarer Zustimmung', 'voting with an adjustable threshold'), tr('ab zwei Spielern, Gäste willkommen', 'from two players, guests welcome')];
		},
		tone: 'amethyst',
		icon: 'pencil',
		planned: false
	}
];

export const gameHref = (id: string) => `/games/${id}/`;

export function getGame(id: string): Game | undefined {
	return GAMES.find((g) => g.id === id);
}

/** The games with a puzzle of the day, in this order: the home page and the bar above every game. */
export const DAILY_GAMES: Game[] = ['wordle', 'sudoku', 'puzzles', 'pixelsweeper'].flatMap((id) => getGame(id) ?? []);
