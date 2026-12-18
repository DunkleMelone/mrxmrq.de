/**
 * The patch notes (/patchnotes/): every update of the site, the newest first. Texts are
 * [German, English]. A new update goes on top; one per deploy day is the rule, small fixes can
 * join the day's update. Secret pages (/aio1–3) and pure operations (backups, Docker) stay out.
 * The history up to 13 Nov 2026 was written afterwards from the git log (docs/patchnotes.md).
 */

export type Area = 'games' | 'gamecenter' | 'minecraft' | 'tools' | 'site';
export type Kind = 'new' | 'better' | 'fix';
export type Pair = [string, string];

export interface Change {
	area: Area;
	kind: Kind;
	text: Pair;
}

export interface Update {
	/** the day it went live, YYYY-MM-DD; also the anchor (#update-<date>) */
	date: string;
	title: Pair;
	summary: Pair;
	tone: string;
	icon: string;
	changes: Change[];
}

export const AREAS: { id: Area; name: Pair; tone: string; icon: string }[] = [
	{ id: 'games', name: ['Games', 'Games'], tone: 'amethyst', icon: 'controller' },
	{ id: 'gamecenter', name: ['Gamecenter', 'Gamecenter'], tone: 'gold', icon: 'coin' },
	{ id: 'minecraft', name: ['Minecraft', 'Minecraft'], tone: 'grass', icon: 'pickaxe' },
	{ id: 'tools', name: ['Werkzeuge', 'Tools'], tone: 'diamond', icon: 'link' },
	{ id: 'site', name: ['Website', 'Website'], tone: 'sky', icon: 'screen' }
];

export const KINDS: Record<Kind, { name: Pair; tone: string }> = {
	new: { name: ['Neu', 'New'], tone: 'grass' },
	better: { name: ['Besser', 'Better'], tone: 'sky' },
	fix: { name: ['Fix', 'Fix'], tone: 'lava' }
};

export const UPDATES: Update[] = [
	{
		date: '2026-12-18',
		title: ['Sudoku-Training', 'Sudoku training'],
		summary: [
			'Sudoku lernen: Tipps, die den nächsten logischen Schritt erklären, auf Handy und PC.',
			'Learn Sudoku: hints that explain the next logical step, on phone and desktop.'
		],
		tone: 'sky',
		icon: 'grid',
		changes: [
			{
				area: 'games',
				kind: 'new',
				text: [
					'Training unter Sudoku: Rätsel von leicht bis Experte, die dein Browser selbst erstellt. Ein Tipp sagt erst, wo du schauen sollst, dann erklärt er Schritt für Schritt, vom versteckten Einer bis zum X-Wing, und markiert die Felder im Brett. Zählt für keine Bestenliste, Serie oder Münzen.',
					'Training under Sudoku: puzzles from easy to expert that your browser makes itself. A hint first says where to look, then explains step by step, from hidden singles to X-Wing, and marks the cells on the board. Counts for no leaderboard, streak or coins.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Techniken gezielt üben: Wähl zum Beispiel X-Wing oder Nacktes Paar und du bekommst Stellungen, in denen genau diese Technik weiterhilft. Trag die Ziffer ein oder streich die richtigen Kandidaten, mit Tipp und Lösung, wenn du feststeckst.',
					'Practise techniques on their own: pick X-Wing or naked pair, say, and get positions where exactly that technique helps. Fill in the digit or strike the right candidates, with a tip and the solution if you get stuck.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Ein Tutorial für jede Technik: Es läuft wie ein Replay Schritt für Schritt auf dem Brett ab, zeigt, wo du schauen musst, markiert das Muster und streicht, was wegfällt.',
					'A tutorial for every technique: it plays step by step on the board like a replay, shows where to look, marks the pattern and strikes what goes.'
				]
			}
		]
	},
	{
		date: '2026-12-13',
		title: ['Neuer Server: Challenges', 'New server: Challenges'],
		summary: [
			'Auf der Minecraft-Seite gibt es jetzt den Challenges-Server mit Live-Status und Statistiken.',
			'The Minecraft page now lists the Challenges server, with live status and stats.'
		],
		tone: 'ender',
		icon: 'pickaxe',
		changes: [
			{
				area: 'minecraft',
				kind: 'new',
				text: [
					'Challenges unter Grinding: ein Paper-Server mit dem Challenges-Plugin. Du siehst, ob er online ist und wer gerade spielt, dazu Spielzeit, Tode und die Bestenlisten.',
					'Challenges under Grinding: a Paper server with the Challenges plugin. You see whether it is online and who is playing, plus play time, deaths and the leaderboards.'
				]
			}
		]
	},
	{
		date: '2026-12-05',
		title: ['Das Portfolio ist da', 'The portfolio is here'],
		summary: [
			'Die Startseite ist jetzt mein Portfolio: ein Weg durch meine Projekte, von Galaxy Wars bis Remote Control.',
			'The home page is now my portfolio: a walk through my projects, from Galaxy Wars to Remote Control.'
		],
		tone: 'gold',
		icon: 'star',
		changes: [
			{
				area: 'site',
				kind: 'new',
				text: [
					'Portfolio auf der Startseite: Beim Scrollen gehst du Station für Station durch meine Projekte, jedes Bild setzt sich dabei aus Teilen zusammen, die von allen Seiten heranfliegen, und beim Weiterscrollen fliegt es wieder auseinander. Ein Pfad schlängelt sich von Projekt zu Projekt, an seiner Spitze wandert die Jahreszahl mit.',
					'Portfolio on the home page: while you scroll you walk stop by stop through my projects, and every picture puts itself together from pieces flying in from all sides, and comes apart again as you scroll on. A path winds from project to project, with the year walking along at its head.'
				]
			},
			{
				area: 'site',
				kind: 'better',
				text: [
					'Die Rätsel des Tages, der Minecraft-Server und die Werkzeuge stehen nicht mehr auf der Startseite. Du findest sie wie gewohnt unter Games, Minecraft, Pixel-Link und Pixel-Kino.',
					'Today’s puzzles, the Minecraft server and the tools are no longer on the home page. You find them as before under Games, Minecraft, Pixel-Link and Pixel-Kino.'
				]
			}
		]
	},
	{
		date: '2026-12-03',
		title: ['Wordle auf Deutsch', 'Wordle in German'],
		summary: [
			'Wordle gibt es jetzt auch auf Deutsch: jeden Tag ein eigenes deutsches Wort, mit Ä, Ö und Ü.',
			'Wordle now comes in German too: a German word of its own every day, with Ä, Ö and Ü.'
		],
		tone: 'grass',
		icon: 'tiles',
		changes: [
			{
				area: 'games',
				kind: 'new',
				text: [
					'Wordle auf Deutsch: Über dem Brett wählst du English oder Deutsch. Jede Sprache hat ihr eigenes Wort des Tages, du kannst also beide lösen. Die deutsche Tastatur ist QWERTZ mit Ä, Ö und Ü.',
					'Wordle in German: above the board you pick English or Deutsch. Each language has its own word of the day, so you can solve both. The German keyboard is QWERTZ with Ä, Ö and Ü.'
				]
			},
			{
				area: 'games',
				kind: 'better',
				text: [
					'Eigene Bestenlisten für das deutsche Wordle. Deine Wordle-Serie läuft weiter, egal in welcher Sprache du löst.',
					'Leaderboards of its own for the German Wordle. Your Wordle streak keeps going whichever language you solve in.'
				]
			},
			{
				area: 'games',
				kind: 'better',
				text: [
					'Die Seite für Spiele zum Herunterladen ist weg: Meine eigenen Spiele ziehen auf eine eigene Seite um.',
					'The page for games to download is gone: my own games are moving to a site of their own.'
				]
			}
		]
	},
	{
		date: '2026-11-15',
		title: ['Dreimal so viele Coins', 'Three times the coins'],
		summary: [
			'Spielen lohnt sich jetzt richtig: Rätsel, Matches, Tages-Quests und Daily Coins bringen das Dreifache.',
			'Playing really pays now: puzzles, matches, daily quests and Daily Coins bring three times as much.'
		],
		tone: 'gold',
		icon: 'coin',
		changes: [
			{
				area: 'gamecenter',
				kind: 'better',
				text: [
					'Dreimal so viele Coins: Spiele, Matches, Turniere, ein gewürfelter Pixel-Pasch, Tages-Quests und Daily Coins (jetzt 150, +30 jeden Tag in Folge) bringen das Dreifache. Ein Rätsel ist damit etwa einen Dreh am Pixel-Bandit wert.',
					'Three times the coins: games, matches, tournaments, a rolled Pixel-Pasch, daily quests and Daily Coins (now 150, +30 every day in a row) pay triple. A puzzle is now worth about one spin of the Pixel-Bandit.'
				]
			},
			{
				area: 'site',
				kind: 'fix',
				text: [
					'Bei 125 % Bildschirmskalierung rutschten die Knöpfe oben rechts unter das Logo. Die Leiste wird jetzt so breit, wie Logo, Tabs und Knöpfe brauchen, und bleibt einzeilig; nur in schmalen Fenstern bekommen die Tabs ihre eigene Zeile.',
					'At 125 % screen scaling the buttons at the top right slipped below the logo. The bar now grows as wide as the logo, the tabs and the buttons need and stays on one row; only in narrow windows do the tabs get a row of their own.'
				]
			},
			{
				area: 'games',
				kind: 'fix',
				text: [
					'Das Bild auf der Pixelsweeper-Karte ist jetzt ein Feld, das wirklich aufgeht: Jede Zahl passt zu den Minen drumherum. Und der Name läuft nicht mehr über den Kartenrand.',
					'The picture on the Pixelsweeper card is now a field that really works out: every number matches the mines around it. And the name no longer runs over the edge of the card.'
				]
			}
		]
	},
	{
		date: '2026-11-14',
		title: ['Pixel-Jack, Pixellette und neue Namen', 'Pixel-Jack, Pixellette and new names'],
		summary: [
			'Zwei neue Tische im Gamecenter: Blackjack gegen die Bank und Roulette, allein oder mit Freunden. Und die Automaten heißen jetzt Pixel-Bandit.',
			'Two new tables in the Gamecenter: Blackjack against the house and roulette, alone or with friends. And the slot machines are called Pixel-Bandit now.'
		],
		tone: 'emerald',
		icon: 'roulette',
		changes: [
			{
				area: 'gamecenter',
				kind: 'new',
				text: [
					'Pixel-Jack: Blackjack gegen die Bank. Chips von 10 bis 1.500 setzen, ziehen, halten, verdoppeln, teilen und versichern. Blackjack zahlt 3:2.',
					'Pixel-Jack: Blackjack against the house. Bet chips from 10 to 1,500, hit, stand, double, split and take insurance. Blackjack pays 3:2.'
				]
			},
			{
				area: 'gamecenter',
				kind: 'new',
				text: [
					'Pixellette: Tisch eröffnen und allein gegen die Bank spielen, oder Freunde einladen und gemeinsam auf dieselbe Kugel setzen, mit Tischwertung.',
					'Pixellette: open a table and play alone against the bank, or invite friends and bet on the same ball together, with a table standing.'
				]
			},
			{
				area: 'gamecenter',
				kind: 'better',
				text: [
					'Neue Namen: Der Spielautomat heißt jetzt Pixel-Bandit, der große Automat Giga Pixel-Bandit.',
					'New names: the slot machine is now Pixel-Bandit, the big machine Giga Pixel-Bandit.'
				]
			},
			{
				area: 'gamecenter',
				kind: 'new',
				text: [
					'Vier neue Quests mit Abzeichen: „Natürlich!“ und „Kartenhai“ bei Pixel-Jack, „Volltreffer“ und „Tischgesellschaft“ bei Pixellette.',
					'Four new quests with badges: “A natural!” and “Card shark” at Pixel-Jack, “Bullseye” and “Table company” at Pixellette.'
				]
			},
			{
				area: 'site',
				kind: 'fix',
				text: [
					'Schärfer: Die Pixelschrift bleibt jetzt auch bei 125 % oder 150 % Bildschirmskalierung und beim Zoomen scharf. Kleine Knöpfe, der Coin-Zähler, das Logo, Spielerköpfe und Symbole waren an manchen Stellen verschwommen oder ungleichmäßig.',
					'Sharper: the pixel font now stays sharp at 125 % or 150 % screen scaling and when zooming. Small buttons, the coin count, the logo, player heads and icons were blurry or uneven in places.'
				]
			},
			{
				area: 'games',
				kind: 'fix',
				text: [
					'Pixelsweeper: Die drei Stufen des freien Spiels stehen in einer Reihe, und die Vorschau passt auf dem Handy wieder in ihren Rahmen. Snake zeichnet sein Feld gestochen scharf.',
					'Pixelsweeper: the three levels of the free game share one row, and the preview fits its frame on phones again. Snake draws its board crisp.'
				]
			},
			{
				area: 'gamecenter',
				kind: 'fix',
				text: [
					'Auf Englisch kommen die Meldungen von Pixellette, Pixel-Jack und den Daily Coins jetzt auch auf Englisch.',
					'In English, the messages of Pixellette, Pixel-Jack and the Daily Coins now come in English too.'
				]
			}
		]
	},
	{
		date: '2026-11-13',
		title: ['Giga-Slots, Daily Coins, Malte-Modus und mehr', 'Giga-Slots, Daily Coins, Malte mode and more'],
		summary: [
			'Der große Automat mit zehn Walzen ist da, Sudoku verzeiht nicht mehr jeden Fehler, und alle Updates stehen jetzt hier.',
			'The big machine with ten reels is here, Sudoku no longer forgives every mistake, and every update is listed here now.'
		],
		tone: 'amethyst',
		icon: 'crown',
		changes: [
			{
				area: 'gamecenter',
				kind: 'new',
				text: [
					'Giga-Slots: der große Automat mit zehn Walzen, Einsätzen bis 20.000 und Gewinnen bis zum 5.000-fachen Einsatz.',
					'Giga-Slots: the big machine with ten reels, bets up to 20,000 and wins up to 5,000 times the bet.'
				]
			},
			{
				area: 'gamecenter',
				kind: 'new',
				text: [
					'Gewinnlinien waagerecht, senkrecht und diagonal. Kreuz, Stern und Volle Linie vervielfachen, Gewinne platzen weg und Neues rutscht nach.',
					'Winning lines across, down and diagonal. Cross, star and full line multiply, wins pop and new symbols drop in.'
				]
			},
			{
				area: 'gamecenter',
				kind: 'new',
				text: [
					'Orbs bis ×100, Freispiele mit einem Multiplikator, der stehen bleibt, und „Doppelt oder nichts“ nach jedem Gewinn.',
					'Orbs up to ×100, free spins with a multiplier that stays, and “double or nothing” after every win.'
				]
			},
			{ area: 'gamecenter', kind: 'new', text: ['Zwei neue Quests: „Kronjuwelen“ und „Giga-Gewinn“.', 'Two new quests: “Crown jewels” and “Giga win”.'] },
			{
				area: 'gamecenter',
				kind: 'new',
				text: [
					'Daily Coins: jeden Tag abholen, 50 am ersten Tag und 10 mehr für jeden Tag in Folge, bis zu 20.000. Wer einen Tag auslässt, fängt wieder bei 50 an.',
					'Daily Coins: claim them every day, 50 on the first day and 10 more for every day in a row, up to 20,000. Miss a day and it starts again at 50.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Eigener Pot in Schach, Pixel-Pasch und Pixel-Ships: jeder trägt ein, wie viele Coins er reingibt, der Sieger nimmt alles.',
					'Custom pot in chess, Pixel-Pasch and Pixel-Ships: everyone enters how many coins they put in, the winner takes it all.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Der Fünferpasch heißt jetzt Pixel-Pasch und bringt 500 Coins. Auf Wunsch fallen die Würfel nacheinander, wie die Walzen am Automaten.',
					'Five of a kind is now called a Pixel-Pasch and brings 500 coins. If you like, the dice fall one after the other, like the reels of the slot machine.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Malte-Modus: freie Sudokus in 16 × 16 mit den Zahlen 1–9 und den Buchstaben A–G, eine eigene Stufe mit Bestenliste und Quest.',
					'Malte mode: free Sudokus in 16 × 16 with the digits 1–9 and the letters A–G, a level of its own with a leaderboard and a quest.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Sudoku hat 3 Herzen: Prüfen kostet für jedes falsche Feld ein Herz. Sind alle weg, ist das Sudoku verloren.',
					'Sudoku has 3 hearts: a check costs one for every wrong cell. With all of them gone the Sudoku is lost.'
				]
			},
			{
				area: 'gamecenter',
				kind: 'better',
				text: [
					'Beide Automaten haben eigene Seiten; im Gamecenter führen Kacheln zu ihnen.',
					'Both machines have pages of their own; tiles in the Gamecenter lead there.'
				]
			},
			{
				area: 'games',
				kind: 'better',
				text: [
					'Das Gamecenter steht als Karte zwischen den Spielen, die Leiste über den Spielen zeigt nur noch die Tagesrätsel.',
					'The Gamecenter is a card among the games, the bar above the games only shows the daily puzzles.'
				]
			},
			{ area: 'site', kind: 'new', text: ['Diese Seite: alle Updates seit dem Start.', 'This page: every update since the start.'] },
			{
				area: 'site',
				kind: 'fix',
				text: [
					'Auf breiten Bildschirmen rutscht der Kasten neben großen Überschriften nicht mehr unter den Text.',
					'On wide screens the box next to big headings no longer slips below the text.'
				]
			},
			{
				area: 'site',
				kind: 'better',
				text: [
					'Die Leiste oben ist flach und ruhiger: keine Kästen mehr, der aktuelle Bereich ist farbig unterstrichen.',
					'The bar at the top is flat and calmer: no more boxes, the current section is underlined in its colour.'
				]
			}
		]
	},
	{
		date: '2026-11-12',
		title: ['Automatengewinne zählen fürs Level', 'Slot wins count for the level'],
		summary: ['Wer am Automaten gewinnt, steigt jetzt auch im Level.', 'Winning at the slot machine now raises your level too.'],
		tone: 'gold',
		icon: 'coin',
		changes: [
			{
				area: 'gamecenter',
				kind: 'better',
				text: [
					'Gewinne am Spielautomaten zählen mit ihrem Plus über dem Einsatz als verdiente Coins, auch rückwirkend für alle bisherigen Drehungen.',
					'Slot machine wins count as earned coins with their profit over the bet, also for every spin before.'
				]
			}
		]
	},
	{
		date: '2026-11-11',
		title: ['Das Gamecenter', 'The Gamecenter'],
		summary: [
			'Jedes Spiel bringt jetzt Coins. Dazu Quests, Abzeichen, Level, Profile und ein Spielautomat.',
			'Every game brings coins now. Plus quests, badges, levels, profiles and a slot machine.'
		],
		tone: 'gold',
		icon: 'coin',
		changes: [
			{
				area: 'gamecenter',
				kind: 'new',
				text: [
					'Coins für Tagesrätsel, freies Spiel, Snake und Matches. Was ein Spiel bringt, steht direkt beim Spiel; alte Erfolge wurden nachgetragen.',
					'Coins for daily puzzles, free play, Snake and matches. What a game pays is shown right at the game; earlier achievements were credited.'
				]
			},
			{
				area: 'gamecenter',
				kind: 'new',
				text: [
					'Drei Tages-Quests, für alle gleich, mit Tagesbonus, und 45 Quests mit Abzeichen in vier Seltenheiten.',
					'Three daily quests, the same for everyone, with a daily bonus, and 45 quests with badges in four rarities.'
				]
			},
			{ area: 'gamecenter', kind: 'new', text: ['Level, eine Spielerliste und öffentliche Profile.', 'Levels, a player list and public profiles.'] },
			{
				area: 'gamecenter',
				kind: 'new',
				text: ['Ein Spielautomat mit drei Walzen, Pixel-Sounds und Autospin.', 'A slot machine with three reels, pixel sounds and autospin.']
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Einsätze in den Lobbys von Schach, Pixel-Pasch und Pixel-Ships: wer gewinnt, nimmt den Pot.',
					'Stakes in the lobbies of chess, Pixel-Pasch and Pixel-Ships: the winner takes the pot.'
				]
			},
			{
				area: 'site',
				kind: 'new',
				text: [
					'Deine Coins oben im Header, Benachrichtigungen erscheinen wie Achievements in der Ecke.',
					'Your coins in the header, notifications pop up like achievements in the corner.'
				]
			}
		]
	},
	{
		date: '2026-11-04',
		title: ['Bestenliste, Pixelsweeper und Sudoku-Replays', 'Leaderboard, Pixelsweeper and Sudoku replays'],
		summary: [
			'Ein eigener Tab für die Rekorde, ein neues Tagesrätsel und Sudokus zum Nachschauen.',
			'A tab of its own for the records, a new daily puzzle and Sudokus to watch again.'
		],
		tone: 'sky',
		icon: 'trophy',
		changes: [
			{
				area: 'site',
				kind: 'new',
				text: ['Bestenliste als eigener Tab mit den Rekorden aller Tagesrätsel.', 'Leaderboard as its own tab with the records of every daily puzzle.']
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Pixelsweeper: Minesweeper als Tagesrätsel und frei, ohne Raten lösbar; Schwer mit 22 × 22 Feldern und 99 Minen.',
					'Pixelsweeper: Minesweeper as a daily puzzle and free, solvable without guessing; hard with 22 × 22 cells and 99 mines.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Zwei Bestenlisten pro Tag und Allzeit-Listen für jedes Tagesrätsel: Bestzeiten, gelöste Tage, beste Serie.',
					'Two boards a day and all-time boards for every daily puzzle: best times, days solved, best streak.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Sudoku-Replays: fertige Partien wie ein Video ansehen. Die Aufnahme lässt sich im Konto abschalten.',
					'Sudoku replays: watch finished games like a video. Recording can be switched off in the account.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: ['Snake: ein goldener Superapfel nach drei schnellen Äpfeln.', 'Snake: a golden super apple after three quick apples.']
			},
			{
				area: 'games',
				kind: 'fix',
				text: ['Flaggen in Pixelsweeper sind auf hellen und dunklen Feldern gut zu sehen.', 'Pixelsweeper flags are easy to see on light and dark cells.']
			}
		]
	},
	{
		date: '2026-10-30',
		title: ['Startseite, Stadt, Land, Fluss und ein großer Check', 'Home page, Stadt, Land, Fluss and a big check-up'],
		summary: [
			'Die Seite wurde einmal komplett durchgeprüft: Sicherheit, Datenschutz, Fehler und Bedienbarkeit. Dazu ein neues Spiel.',
			'The whole site got a check-up: security, privacy, bugs and accessibility. Plus a new game.'
		],
		tone: 'grass',
		icon: 'check',
		changes: [
			{
				area: 'site',
				kind: 'new',
				text: [
					'Eine echte Startseite mit den Tagesrätseln, dem Minecraft-Server und den Werkzeugen.',
					'A real home page with the daily puzzles, the Minecraft server and the tools.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Stadt, Land, Fluss mit Freunden: eigene Kategorien, und über die Antworten wird abgestimmt.',
					'Stadt, Land, Fluss with friends: your own categories, and everyone votes on the answers.'
				]
			},
			{
				area: 'games',
				kind: 'better',
				text: [
					'Tagesrätsel starten erst mit einem Klick, vorher zeigt ein verpixeltes Bild nichts vom Rätsel. Wordle startet mit dem ersten Wort.',
					'Daily puzzles only start with a click; before that a pixelated picture shows nothing of the puzzle. Wordle starts with the first word.'
				]
			},
			{
				area: 'games',
				kind: 'better',
				text: [
					'Sudoku beginnt mit einer Auswahl: Tagesrätsel oder freies Spiel nach Stufe.',
					'Sudoku starts with a choice: the daily puzzle or a free game by level.'
				]
			},
			{
				area: 'site',
				kind: 'better',
				text: [
					'Sicherheit und Datenschutz verbessert, unter anderem Kamerabilder nur mit Zustimmung beider Seiten und weniger gespeicherte Daten.',
					'Better security and privacy, among other things camera pictures only with consent on both sides and less data kept.'
				]
			},
			{
				area: 'site',
				kind: 'new',
				text: ['Eine eigene Fehlerseite, Linkvorschauen beim Teilen und eine schneller ladende Schrift.', 'An own error page, link previews when sharing and a faster font.']
			},
			{
				area: 'games',
				kind: 'fix',
				text: [
					'Ein Zug in Pixel-Ships und privaten Pixel-Pasch-Partien hat 5 Minuten; das Schachbrett passt sich dem Fenster an.',
					'A turn in Pixel-Ships and private Pixel-Pasch games has 5 minutes; the chess board fits the window.'
				]
			},
			{
				area: 'site',
				kind: 'fix',
				text: ['Besser per Tastatur und Screenreader bedienbar.', 'Easier to use with the keyboard and screen readers.']
			}
		]
	},
	{
		date: '2026-10-29',
		title: ['Deutsch und Englisch', 'German and English'],
		summary: ['Die ganze Seite gibt es jetzt in zwei Sprachen.', 'The whole site is available in two languages now.'],
		tone: 'sky',
		icon: 'book',
		changes: [
			{
				area: 'site',
				kind: 'new',
				text: [
					'Ein Sprachumschalter im Header: alle Seiten, Spiele und Meldungen auf Deutsch und Englisch.',
					'A language switch in the header: every page, game and message in German and English.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Pixel-Ships: Schiffe drehen sich in alle vier Richtungen, die Lobby geht in zwei Schritten (erst Kommandant, dann Flotte).',
					'Pixel-Ships: ships turn in all four directions, the lobby goes in two steps (commander first, then the fleet).'
				]
			},
			{
				area: 'games',
				kind: 'better',
				text: [
					'Sudoku hebt Notizen der gewählten Zahl hervor, die Bestenlisten zeigen die Prüfungen.',
					'Sudoku highlights notes of the selected digit, the leaderboards show the checks.'
				]
			},
			{
				area: 'site',
				kind: 'fix',
				text: ['Eine einheitliche Pixel-Checkbox auf der ganzen Seite.', 'One pixel checkbox across the whole site.']
			}
		]
	},
	{
		date: '2026-10-28',
		title: ['Pixel-Ships und ein besseres Pixel-Quiz', 'Pixel-Ships and a better Pixel-Quiz'],
		summary: ['Seeschlacht zu zweit und eine Quizshow, die sich wie eine echte anfühlt.', 'Naval battle for two and a quiz show that feels like a real one.'],
		tone: 'lapis',
		icon: 'cannon',
		changes: [
			{
				area: 'games',
				kind: 'new',
				text: [
					'Pixel-Ships: Seeschlacht zu zweit mit Kommandanten und Fähigkeiten. Ein Treffer behält den Zug.',
					'Pixel-Ships: naval battle for two with commanders and abilities. A hit keeps the turn.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Pixel-Quiz: Antwortrecht für den Gewählten, Buzzer für alle, Countdown, Start-Jingle, Siegertreppchen und Zwischenstand.',
					'Pixel-Quiz: right to answer for the picked player, a buzzer for all, countdown, start jingle, podium and interim ranking.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Pixel-Quiz: eine Konsole für die Moderation, Zeiten beim Erstellen der Lobby wählbar.',
					'Pixel-Quiz: a console for the host, times chosen when creating the lobby.'
				]
			},
			{
				area: 'games',
				kind: 'fix',
				text: [
					'Pixel-Ships zählt die Energie pro Schuss; eine geschlossene Pixel-Pasch-Lobby leert den Warteraum überall.',
					'Pixel-Ships counts energy per shot; a closed Pixel-Pasch lobby empties the waiting room everywhere.'
				]
			}
		]
	},
	{
		date: '2026-10-26',
		title: ['Pixel-Pasch, Pixel-Link und Pixel-Kino', 'Pixel-Pasch, Pixel-Link and Pixel-Kino'],
		summary: ['Ein Würfelspiel für bis zu vier und zwei Werkzeuge mit eigenem Tab.', 'A dice game for up to four and two tools with a tab of their own.'],
		tone: 'redstone',
		icon: 'dice',
		changes: [
			{
				area: 'games',
				kind: 'new',
				text: [
					'Pixel-Pasch: würfeln mit bis zu vier, mit Lobbys, K.-o.-Turnieren und einer Party bei jedem Fünferpasch.',
					'Pixel-Pasch: dice for up to four, with lobbies, knockout tournaments and a party for every five of a kind.'
				]
			},
			{
				area: 'tools',
				kind: 'new',
				text: ['Pixel-Link: kurze Links mit QR-Code und Aufrufzahlen, ohne Tracking.', 'Pixel-Link: short links with QR code and click counts, without tracking.']
			},
			{
				area: 'tools',
				kind: 'new',
				text: ['Pixel-Kino: YouTube zusammen schauen, synchron und mit Chat.', 'Pixel-Kino: watch YouTube together, in sync and with chat.']
			},
			{
				area: 'games',
				kind: 'better',
				text: ['Pixel-Icons für die Schalter von Ton und Kamera.', 'Pixel icons for the sound and camera switches.']
			}
		]
	},
	{
		date: '2026-10-25',
		title: ['Games, Konten, Schach und Pixel-Quiz', 'Games, accounts, chess and Pixel-Quiz'],
		summary: [
			'Der größte Tag: Konten, die ersten Spiele mit Tagesrätseln, eine Quizshow und Schach.',
			'The biggest day: accounts, the first games with daily puzzles, a quiz show and chess.'
		],
		tone: 'amethyst',
		icon: 'controller',
		changes: [
			{
				area: 'site',
				kind: 'new',
				text: ['Konten: registrieren, anmelden, Einstellungen und deine Daten.', 'Accounts: sign up, sign in, settings and your data.']
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Die ersten Spiele: Wordle, Sudoku mit Notizen, das Logikrätsel Zip und Snake, mit Serien und Bestenlisten.',
					'The first games: Wordle, Sudoku with notes, the logic puzzle Zip and Snake, with streaks and leaderboards.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: [
					'Pixel-Quiz: eine Quizshow mit Lobbys, Buzzer, eigenen Fragen zum Importieren und Kamera, wenn man will.',
					'Pixel-Quiz: a quiz show with lobbies, buzzer, your own questions to import and a camera if you like.'
				]
			},
			{
				area: 'games',
				kind: 'new',
				text: ['Schach online: gewertet mit Elo, privat oder im Turnier.', 'Chess online: rated with Elo, private or in a tournament.']
			},
			{
				area: 'minecraft',
				kind: 'new',
				text: ['„Alle Statistiken“ wie im Statistik-Bildschirm von Minecraft.', '“All statistics” like Minecraft’s statistics screen.']
			},
			{
				area: 'site',
				kind: 'new',
				text: [
					'Neue Navigation und Footer, ein Tag-und-Nacht-Himmel in den Kopfbereichen, Impressum und Datenschutzerklärung.',
					'New navigation and footer, a day and night sky in the page headers, legal notice and privacy policy.'
				]
			}
		]
	},
	{
		date: '2026-10-24',
		title: ['Minecraft im neuen Look', 'Minecraft in a new look'],
		summary: ['Farbige Bänder, Pixel-Boxen und viel mehr Statistiken.', 'Colourful bands, pixel boxes and many more statistics.'],
		tone: 'grass',
		icon: 'cube',
		changes: [
			{
				area: 'site',
				kind: 'new',
				text: [
					'Neues Design: farbige Bänder, Pixel-Boxen, schwebende Blöcke und Inhalte, die beim Scrollen einblenden.',
					'New design: colourful bands, pixel boxes, floating blocks and content that fades in as you scroll.'
				]
			},
			{
				area: 'minecraft',
				kind: 'new',
				text: [
					'Projektseiten neu aufgebaut: neun Bestenlisten, Events, Spielzeiten, Favoriten und ein Fun Fact.',
					'Project pages rebuilt: nine leaderboards, events, play times, favourites and a fun fact.'
				]
			},
			{
				area: 'minecraft',
				kind: 'new',
				text: [
					'Spielerseiten mit Statistiken, Extras, Spielzeiten und Events; deutsche Minecraft-Namen, Fortschritte und Todesnachrichten.',
					'Player pages with stats, extras, play times and events; German Minecraft names, advancements and death messages.'
				]
			}
		]
	},
	{
		date: '2026-10-11',
		title: ['Minecraft-Statistiken', 'Minecraft statistics'],
		summary: ['Die erste richtige Version: die Minecraft-Projekte mit Live-Zahlen.', 'The first real version: the Minecraft projects with live figures.'],
		tone: 'diamond',
		icon: 'pickaxe',
		changes: [
			{
				area: 'minecraft',
				kind: 'new',
				text: [
					'Minecraft-Projekte mit Bestenlisten, Spielerseiten und dem Status des Servers.',
					'Minecraft projects with leaderboards, player pages and the server’s status.'
				]
			},
			{
				area: 'minecraft',
				kind: 'new',
				text: ['Archivierte Projekte, Kategorien und Welten zum Herunterladen.', 'Archived projects, categories and worlds to download.']
			},
			{
				area: 'site',
				kind: 'new',
				text: ['Das Pixel-Design mit Navigation, Dark Mode und dem Zylinder-Logo.', 'The pixel design with navigation, dark mode and the top hat logo.']
			}
		]
	},
	{
		date: '2026-09-23',
		title: ['Der Anfang', 'The beginning'],
		summary: ['mrxmrq.de bekommt ein Grundgerüst.', 'mrxmrq.de gets its foundation.'],
		tone: 'dirt',
		icon: 'flag',
		changes: [{ area: 'site', kind: 'new', text: ['Die Seite ist online, noch ganz leer.', 'The site is online, still completely empty.'] }]
	}
];

/** the newest update (the list is newest first) */
export const LATEST = UPDATES[0];
