<script lang="ts">
	import { tr } from '$lib/i18n';
	import LegalText from '$lib/components/LegalText.svelte';
	import PageHero from '$lib/components/PageHero.svelte';
	import { AUTHORITY, OPERATOR, PRIVACY_UPDATED } from '$lib/legal';
</script>

<svelte:head>
	<title>{tr('Datenschutz', 'Privacy')} · mrxmrq</title>
	<meta name="robots" content="noindex" />
</svelte:head>

<PageHero
	eyebrow={tr('Rechtliches', 'Legal')}
	title={tr('Datenschutz', 'Privacy')}
	lead={tr(
		'Was diese Website über dich speichert, warum, wie lange und welche Rechte du hast. Kurz gesagt: so wenig wie möglich.',
		'What this website stores about you, why, for how long and what rights you have. In short: as little as possible.'
	)}
/>

<LegalText>
	<h2>Verantwortlicher</h2>
	<p>Verantwortlich für die Datenverarbeitung auf dieser Website (Art. 4 Nr. 7 DSGVO):</p>
	<address>
		{OPERATOR.name}<br />
		{OPERATOR.street}<br />
		{OPERATOR.city}<br />
		E-Mail: <a href="mailto:{OPERATOR.email}">{OPERATOR.email}</a>
	</address>

	<h2>Das Wichtigste in Kürze</h2>
	<ul>
		<li>
			Kein Tracking, keine Werbung, keine Analyse-Tools. Inhalte von Dritten gibt es nur im Pixel-Kino: YouTube-Videos,
			und die erst, wenn du zustimmst.
		</li>
		<li>Ein Konto ist freiwillig und besteht nur aus Benutzername und Passwort, ohne E-Mail-Adresse.</li>
		<li>Passwörter werden nur als nicht umkehrbarer Hash gespeichert.</li>
		<li>Dein Konto kannst du jederzeit selbst sofort löschen und deine Daten herunterladen.</li>
		<li>Der Webserver schreibt keine Zugriffsprotokolle.</li>
		<li>Kamerabilder im Pixel-Quiz sind freiwillig, laufen direkt zwischen den Mitspielern und werden nicht gespeichert.</li>
		<li>Kurzlinks (Pixel-Link) zählen Aufrufe nur als Summen pro Tag und Herkunfts-Domain, ohne IP-Adressen.</li>
	</ul>

	<h2>Aufruf der Website</h2>
	<h3>Hosting</h3>
	<p>
		Die Website läuft auf einem eigenen Server des Betreibers in Deutschland. Der Webserver schreibt keine
		Zugriffsprotokolle; deine IP-Adresse wird dort nicht gespeichert.
	</p>
	<h3>Cloudflare</h3>
	<p>
		Die Website wird über das Netzwerk von Cloudflare ausgeliefert (Cloudflare, Inc., 101 Townsend St., San Francisco,
		CA 94107, USA). Cloudflare verbindet deinen Browser verschlüsselt mit unserem Server, schützt ihn vor Angriffen und
		verarbeitet dazu technisch notwendige Daten: deine IP-Adresse, die aufgerufene Adresse, Datum und Uhrzeit sowie
		Angaben zu Browser und Betriebssystem.
	</p>
	<p>
		Rechtsgrundlage ist unser berechtigtes Interesse an einer sicheren und zuverlässigen Bereitstellung der Website
		(Art. 6 Abs. 1 lit. f DSGVO). Cloudflare verarbeitet die Daten als Auftragsverarbeiter auf Grundlage eines
		Auftragsverarbeitungsvertrags (Art. 28 DSGVO). Dabei können Daten in die USA übermittelt werden; Cloudflare ist
		unter dem EU-US Data Privacy Framework zertifiziert, für das ein Angemessenheitsbeschluss der EU-Kommission besteht
		(Art. 45 DSGVO). Mehr dazu in der <a href="https://www.cloudflare.com/de-de/privacypolicy/" rel="noopener"
			>Datenschutzerklärung von Cloudflare</a
		>.
	</p>

	<h2>Benutzerkonto</h2>
	<p>Für die Browser-Games kannst du ein Konto anlegen. Dabei speichern wir:</p>
	<ul>
		<li>deinen Benutzernamen,</li>
		<li>dein Passwort ausschließlich als Hash (Argon2id, zusätzlich mit einem geheimen Schlüssel),</li>
		<li>deinen Wiederherstellungscode ebenfalls nur als Hash,</li>
		<li>wann das Konto angelegt und wann das Passwort zuletzt geändert wurde,</li>
		<li>ob du auf Bestenlisten erscheinen möchtest und ob deine Sudoku-Partien als Replay aufgenommen werden,</li>
		<li>deine Anmeldungen (Sitzungen): einen Hash des Sitzungsschlüssels, Anmeldezeitpunkt und Ablaufdatum,</li>
		<li>
			deine Partien in den Browser-Games: Spiel, Tag, Ergebnis, Start- und Endzeit, Versuche, Fehler und Hinweise sowie
			den Spielstand (bei Wordle die geratenen Wörter, bei Sudoku und Zip deine Eingaben, bei Snake deine
			Lenkbewegungen, bei Pixelsweeper die aufgedeckten Felder und deine Flaggen, die Zahl deiner Klicks und der
			richtig markierten und ausgelösten Minen; bei beendeten Sudokus auch die Reihenfolge deiner Eingaben mit ihrem
			Zeitpunkt für das Replay),
		</li>
		<li>daraus berechnet deine Serien (Streaks) und Bestwerte.</li>
	</ul>
	<p>
		Wir fragen keine E-Mail-Adresse, keinen echten Namen und kein Geburtsdatum ab. Die Daten dienen nur dazu, dich
		anzumelden, deine Spielstände zu speichern und Bestenlisten zu zeigen. Rechtsgrundlage ist die Bereitstellung des
		Kontos, das du anlegst (Art. 6 Abs. 1 lit. b DSGVO). Ein Konto ist freiwillig.
	</p>
	<p>
		Ein Konto gibt es ab 18 Jahren. Die Daten bleiben gespeichert, bis du das Konto löschst. Auf der
		<a href="/account/">Kontoseite</a> kannst du es jederzeit sofort und vollständig löschen, samt allem, was dazugehört.
		Sitzungen enden mit der Abmeldung oder 15 bis 30 Tage nach der letzten Nutzung.
	</p>
	<p>
		Damit bei einem Defekt nichts verloren geht, sichern wir die Datenbank einmal täglich auf einer zweiten Festplatte
		desselben Servers. Sicherungen löschen wir nach 30 Tagen; ein gelöschtes Konto ist also spätestens 30 Tage später
		auch dort verschwunden. Rechtsgrundlage ist unser berechtigtes Interesse, die Daten vor Verlust zu schützen (Art. 6
		Abs. 1 lit. f DSGVO).
	</p>

	<h3>Bestenlisten</h3>
	<p>
		Auf Bestenlisten erscheinen dein Benutzername und deine Ergebnisse öffentlich. Beim Wordle zeigt „Spielen gerade“
		außerdem, wer das Rätsel des Tages gerade spielt oder heute fertig ist: den Benutzernamen und nur die Farben der
		Versuche, nie die Buchstaben. Beendete Sudokus erscheinen außerdem als Replay mit deinem Benutzernamen: Andere
		können sich deine Eingaben und Notizen in ihrer Reihenfolge und mit ihren Zeiten ansehen (die Replays des
		heutigen Tages-Sudokus erst, wenn sie es selbst beendet haben). In den Kontoeinstellungen kannst du beides
		jederzeit abschalten, die Bestenlisten und die Aufnahme von Replays; deine Ergebnisse zählen dann weiter nur für
		dich, deine bisherigen Replays siehst nur du, und ohne Aufnahme speichern wir keine neuen. Rechtsgrundlage ist
		Art. 6 Abs. 1 lit. b DSGVO.
	</p>

	<h3 id="gamecenter">Gamecenter: Coins, Quests und Abzeichen</h3>
	<p>
		Mit Konto bringen deine Spiele Coins, Quests und Abzeichen. Dafür speichern wir zu deinem Konto: dein Coin-Guthaben
		und wie viele Coins du insgesamt verdient hast, jede Buchung (Betrag, Stand danach, wofür, Zeitpunkt), welche Quests
		du wann abgeschlossen und welche Abzeichen du wann bekommen hast, an welchen Tagen du ein Spiel beendet hast (für
		„Tage in Folge“), deine Drehungen am Pixel-Bandit (Einsatz, Symbole, Gewinn, Zeitpunkt) den Tag deiner letzten Daily Coins und wie viele Tage in Folge du sie abgeholt hast, und am Giga Pixel-Bandit (Einsatz, Gewinn,
		Freispiele, „Doppelt oder nichts“, Zeitpunkt), deine Hände bei Pixel-Jack (Einsatz, Karten, Züge, was zurückkam,
		Zeitpunkt), deine Runden bei Pixellette (Tisch-Code, gezogene Zahl, deine Einsätze je Feld, was zurückkam, wie
		viele mitgesetzt haben, Zeitpunkt) und deine
		Benachrichtigungen (die neuesten 200). Den Fortschritt der Quests berechnet der Server aus deinen gespeicherten
		Partien und Spielen. Coins sind reines Spielgeld: Man kann sie weder kaufen noch verkaufen noch auszahlen.
		An einem Roulette-Tisch sehen die anderen, die dort sitzen, deinen Kontonamen, deine Chips der laufenden Runde und
		deine Tischwertung; das bleibt im Speicher des Servers und endet mit dem Tisch.
	</p>
	<p>
		Bei Konten, die auf Bestenlisten erscheinen, sind öffentlich: die Spielerliste und dein Profil mit Benutzername, Datum
		der Anmeldung, Level, verdienten Coins, Abzeichen mit Datum, abgeschlossenen Quests und Zahlen je Spiel (zum Beispiel
		gelöste Rätsel, Siege, Bestwerte). Dein Guthaben, deine Buchungen, Drehungen und Benachrichtigungen siehst nur du.
		Schaltest du „Mit meinem Namen auf Bestenlisten erscheinen“ aus, verschwinden Profil und Eintrag in der Spielerliste.
		Alles wird mit dem Konto gelöscht und ist Teil des Datenexports. Rechtsgrundlage ist Art. 6 Abs. 1 lit. b DSGVO.
	</p>

	<h3>Spielen ohne Konto</h3>
	<p>
		Die Tagesrätsel, Sudoku und Pixelsweeper kannst du auch ohne Konto spielen. Dann speichern wir die Partie ohne jeden Bezug zu
		deiner Person: Spiel, Tag, Ergebnis, Zeiten, Spielstand und einen zufälligen Gastnamen wie „Gast · 7QK2“, mit dem
		gelöste Tagesrätsel auf der Gäste-Bestenliste erscheinen. Damit die Partie nach dem Neuladen weitergeht, liegt ein
		zufälliger Schlüssel dazu im lokalen Speicher deines Browsers. Gast-Partien löschen wir nach 7 Tagen. Snake ohne
		Konto läuft nur in deinem Browser. Rechtsgrundlage ist unser berechtigtes Interesse, die Spiele ohne Anmeldung
		anzubieten (Art. 6 Abs. 1 lit. f DSGVO).
	</p>

	<h3>Schutz vor Missbrauch</h3>
	<p>
		Um Passwörter vor Ausprobieren zu schützen, begrenzen wir fehlgeschlagene Anmeldungen und neue Konten, gegen
		Massen-Einträge auch neue Partien, Lobbys und Beitritte im Pixel-Quiz, im Schach, bei Pixel-Pasch, Pixel-Ships und Stadt, Land, Fluss, bei Kurzlinks
		außerdem Aufrufe, unbekannte Codes, neue Links und Meldungen. Dafür nutzt
		der Server deine IP-Adresse kurzzeitig im Arbeitsspeicher, etwa 60 Minuten; sie wird nicht auf die Festplatte
		geschrieben. Rechtsgrundlage ist unser berechtigtes Interesse an der Sicherheit der Konten (Art. 6 Abs. 1 lit. f
		DSGVO).
	</p>

	<h2>Pixel-Quiz</h2>
	<p>
		Für eine Quiz-Lobby verarbeiten wir nur, was das Spiel braucht: den Namen der Lobby, den Benutzernamen des Hosts,
		die Namen der Mitspielenden (ohne Konto frei gewählt), die Punkte und den Spielstand. Ein Lobby-Passwort liegt nur
		als Hash vor. All das hält der Server ausschließlich im Arbeitsspeicher und vergisst es, sobald die Lobby endet: 2
		Minuten nachdem der Host gegangen ist, 30 Minuten ohne Aktion oder 10 Minuten nach Spielende. Ein Neustart des
		Servers beendet alle Lobbys.
	</p>
	<p>
		Lädt der Host ein eigenes Board hoch, speichern wir die Fragen und Bilder auf dem Server, bis die Lobby endet, und
		löschen sie dann. Bitte lade nur Inhalte hoch, die du verwenden darfst. Rechtsgrundlage ist die Bereitstellung des
		Spiels, das ihr nutzt (Art. 6 Abs. 1 lit. b DSGVO).
	</p>
	<h3>Kamera</h3>
	<p>
		Die Kamera ist freiwillig und nur im Pixel-Quiz möglich, ohne Mikrofon (gesprochen wird zum Beispiel im Discord).
		Schaltest du sie ein, geht dein Kamerabild direkt von deinem Browser zu den Browsern der anderen in der Lobby
		(Peer-to-Peer, WebRTC); es läuft nicht über unseren Server und wird nirgends aufgezeichnet. Dabei sehen die anderen
		Teilnehmenden technisch deine IP-Adresse, und deine IP-Adresse wird dem STUN-Dienst von Cloudflare übermittelt, der
		den Browsern hilft, sich zu finden. Dasselbe gilt, wenn du ohne eigene Kamera auf „Kameras der anderen anzeigen“
		klickst: Dein Browser verbindet sich dann mit denen, die ihre Kamera an haben. Ohne einen dieser Klicks baut dein
		Browser keine Verbindung auf. Rechtsgrundlage ist deine Einwilligung, die du mit dem Klick gibst und mit dem
		Ausschalten oder Ausblenden jederzeit widerrufst (Art. 6 Abs. 1 lit. a DSGVO).
	</p>

	<h2>Schach</h2>
	<p>
		Für Schachpartien speichern wir, was das Spiel und die Wertung brauchen: die beiden Spielenden (Benutzername, ohne
		Konto ein frei gewählter Name), alle Züge, die Bedenkzeiten, das Ergebnis mit seinem Grund und bei gewerteten
		Partien die Elo-Wertung vor der Partie und ihre Änderung. Zu deinem Konto speichern wir deine aktuelle und deine
		beste Wertung und deine Bilanz (Siege, Remis, Niederlagen). Bei Turnieren kommen der Name des Turniers, die
		Teilnehmenden, die Setzliste, der Turnierbaum und die Plätze dazu. Laufende Partien liegen in der Datenbank, damit
		sie einen Neustart des Servers überstehen; offene Lobbys und die Suche nach einem Gegner hält der Server nur im
		Arbeitsspeicher.
	</p>
	<p>
		Eine Partie sehen nur die beiden Spielenden, Turnierpartien auch die anderen Teilnehmenden des Turniers. Öffentlich
		sind die Schach-Rangliste und die Spielerprofile mit Wertung, Bilanz, Turnierplätzen und den letzten gewerteten und
		Turnierpartien, aber nur bei Konten, bei denen „Mit meinem Namen auf Bestenlisten erscheinen“ an ist. Gegner, bei
		denen es aus ist, stehen dort ohne Namen; private Partien erscheinen nie auf einem öffentlichen Profil.
	</p>
	<p>
		Partien mit einem Gast löschen wir 7 Tage nach ihrem Ende, abgebrochene Partien nach einem Tag, nie gestartete
		Turniere nach einem Tag. Partien und Turniere zwischen Konten bleiben als Spielverlauf und Grundlage der Wertung
		gespeichert, solange es die Konten gibt. Löschst du dein Konto, löschen wir deine Wertung; in den Partien und
		Turnieren deiner Gegner steht dann „Gelöschtes Konto“ statt deines Namens. Rechtsgrundlage ist die Bereitstellung
		des Spiels, das du nutzt (Art. 6 Abs. 1 lit. b DSGVO).
	</p>
	<p>
		Bei den Schach-Puzzles speichern wir zu deinem Konto deine Puzzle-Wertung, deine beste Wertung, die Zahl gelöster und
		nicht gelöster Puzzles, deine Serie und je Versuch das Puzzle, deine Züge, das Ergebnis und die Änderung der
		Wertung. Das Puzzle des Tages und Puzzle Rush speichern wir wie die anderen täglichen Spiele (Zeit, Fehler, Tipps,
		Punkte), auch für die Bestenlisten. In der Rangliste der Puzzle-Wertung stehst du nur, wenn „Mit meinem Namen auf
		Bestenlisten erscheinen“ an ist. Löschst du dein Konto, löschen wir das alles mit. Rechtsgrundlage ist die
		Bereitstellung des Spiels (Art. 6 Abs. 1 lit. b DSGVO).
	</p>

	<h2>Pixel-Pasch</h2>
	<p>
		Für Pixel-Pasch-Spiele speichern wir, was das Spiel braucht: die Spielenden (Benutzername, ohne Konto ein frei gewählter
		Name), die Reihenfolge, die Würfel, die Spielzettel, die Punkte und Plätze sowie, wer ein Spiel vorzeitig verlassen hat.
		Laufende Spiele liegen in der Datenbank, damit sie einen Neustart des Servers überstehen; offene Lobbys hält der Server
		nur im Arbeitsspeicher. Bei Turnieren kommen der Name des Turniers, die Teilnehmenden, die ausgeloste Setzliste, der
		Turnierbaum mit den Ergebnissen und die Plätze dazu. Aus deinen beendeten Spielen berechnen wir deine Statistik (Spiele,
		Siege, bestes Spiel, Schnitt, Pixel-Pasche, Turnierplätze).
	</p>
	<p>
		Ein Spiel sehen nur die, die mitspielen, Turnierspiele auch die anderen Teilnehmenden des Turniers. Öffentlich ist die
		Pixel-Pasch-Bestenliste mit deinem besten Spiel, aber nur bei Konten, bei denen „Mit meinem Namen auf Bestenlisten
		erscheinen“ an ist. Machst du eine Lobby öffentlich, steht sie mit deinem Namen und der Zahl der Mitspielenden in der
		Liste offener Lobbys, bis das Spiel startet.
	</p>
	<p>
		Spiele mit einem Gast löschen wir 7 Tage nach ihrem Ende, abgebrochene Spiele nach einem Tag, nie gestartete Turniere
		nach einem Tag. Spiele und Turniere zwischen Konten bleiben als Spielverlauf gespeichert, solange es die Konten gibt.
		Löschst du dein Konto, steht in den Spielen und Turnieren der anderen „Gelöschtes Konto“ statt deines Namens.
		Rechtsgrundlage ist die Bereitstellung des Spiels, das du nutzt (Art. 6 Abs. 1 lit. b DSGVO).
	</p>

	<h2 id="pixel-ships">Pixel-Ships</h2>
	<p>
		Für Pixel-Ships-Spiele speichern wir, was das Spiel braucht: die beiden Spielenden (Benutzername, ohne Konto ein frei
		gewählter Name), den Modus, die gewählten Kommandanten, die Aufstellung beider Flotten, jeden Schuss, jede eingesetzte
		Fähigkeit mit ihrem Ergebnis, die Energie, den Sieger und wer ein Spiel vorzeitig verlassen hat. Laufende Spiele liegen
		in der Datenbank, damit sie einen Neustart des Servers überstehen; offene Lobbys hält der Server nur im Arbeitsspeicher.
		Aus deinen beendeten Spielen berechnen wir deine Statistik (Spiele, Siege, Treffer und Fehlschüsse, versenkte Schiffe,
		eingesetzte Fähigkeiten, nach Modus und Kommandant).
	</p>
	<p>
		Ein Spiel sehen nur die beiden, die es spielen, und jeder nur die eigene Flotte; die gegnerische erst nach dem Ende.
		Öffentlich ist die Pixel-Ships-Bestenliste mit deinen Siegen, Spielen und deiner Trefferquote, aber nur bei Konten, bei
		denen „Mit meinem Namen auf Bestenlisten erscheinen“ an ist. Machst du eine Lobby öffentlich, steht sie mit deinem
		Namen und dem Modus in der Liste offener Lobbys, bis das Spiel startet.
	</p>
	<p>
		Spiele mit einem Gast löschen wir 7 Tage nach ihrem Ende, abgebrochene Spiele nach einem Tag. Spiele zwischen Konten
		bleiben als Spielverlauf gespeichert, solange es die Konten gibt. Löschst du dein Konto, steht in den Spielen der
		anderen „Gelöschtes Konto“ statt deines Namens. Rechtsgrundlage ist die Bereitstellung des Spiels, das du nutzt (Art.
		6 Abs. 1 lit. b DSGVO).
	</p>

	<h2 id="stadt-land-fluss">Stadt, Land, Fluss</h2>
	<p>
		Für eine Lobby von Stadt, Land, Fluss verarbeiten wir nur, was das Spiel braucht: den Benutzernamen des Hosts, die
		Namen der Mitspielenden (ohne Konto frei gewählt), die Kategorien und Regeln, eure Antworten, eure Stimmen und die
		Punkte. All das hält der Server ausschließlich im Arbeitsspeicher und vergisst es, sobald die Lobby endet: 2 Minuten
		nachdem der Host eine wartende Lobby verlassen hat, 30 Minuten ohne Aktion in einer wartenden Lobby oder 30 Minuten
		nach Spielende. Ein Neustart des Servers beendet alle Lobbys und Spiele. Es gibt keine Statistik und keine
		Bestenliste für dieses Spiel.
	</p>
	<p>
		Antworten sehen die anderen erst, wenn die Runde zu Ende ist, und dann nur die Mitspielenden. Wie jemand abgestimmt
		hat, sieht niemand: Nach der Abstimmung werden nur die Summen gezeigt. Schreibe bitte nichts in die Felder, was die
		anderen nicht lesen sollen. Machst du eine Lobby öffentlich, steht sie mit deinem Namen, der Zahl der Spielenden und
		der Zahl der Kategorien in der Liste offener Lobbys, bis das Spiel startet. Rechtsgrundlage ist die Bereitstellung
		des Spiels, das ihr nutzt (Art. 6 Abs. 1 lit. b DSGVO).
	</p>

	<h2 id="pixel-kino">Pixel-Kino (Videos zusammen schauen)</h2>
	<p>
		Für einen Kino-Raum verarbeiten wir nur, was der Raum braucht: seinen Namen, den Benutzernamen des Hosts, die Namen
		der Teilnehmenden (ohne Konto frei gewählt), wer verbunden ist und wie es ihrem Player geht (lädt, läuft, Fehler,
		Abstand zum Raum), das gewählte YouTube-Video mit Titel und Länge, den Abspielstand und die Chat-Nachrichten (die
		letzten 50). All das hält der Server ausschließlich im Arbeitsspeicher und vergisst es, wenn der Raum endet: wenn
		der Host ihn schließt, 10 Minuten nachdem niemand mehr verbunden ist, spätestens nach 24 Stunden oder bei einem
		Neustart des Servers. Videos selbst laufen nie über unseren Server. Rechtsgrundlage ist die Bereitstellung der
		Funktion, die ihr nutzt (Art. 6 Abs. 1 lit. b DSGVO).
	</p>
	<h3>YouTube</h3>
	<p>
		Die Videos kommen von YouTube, einem Dienst der Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Irland.
		Der Player wird erst geladen, wenn du im Raum auf „YouTube laden“ klickst; vorher stellt dein Browser keine
		Verbindung zu YouTube her. Danach lädt dein Browser den Player von youtube-nocookie.com und Skripte von youtube.com;
		dabei erhält Google deine IP-Adresse, Angaben zu Browser und Gerät und welches Video du ansiehst, und YouTube kann
		Daten im Speicher deines Browsers ablegen. Google kann diese Daten auch in den USA verarbeiten; Google ist unter dem
		EU-US Data Privacy Framework zertifiziert (Art. 45 DSGVO). Was Google mit den Daten macht, steht in der
		<a href="https://policies.google.com/privacy?hl=de" rel="noopener">Datenschutzerklärung von Google</a>.
	</p>
	<p>
		Rechtsgrundlage ist deine Einwilligung (Art. 6 Abs. 1 lit. a DSGVO, § 25 Abs. 1 TDDDG). Du kannst sie jederzeit mit
		„YouTube ausschalten“ unter dem Video widerrufen; ohne YouTube bleibst du im Raum und kannst chatten. Wenn du
		„Auf diesem Gerät merken“ wählst, merkt sich dein Browser die Zustimmung (<code>kino:youtube</code>, siehe unten).
	</p>

	<h2>Pixel-Link (Kurzlinks)</h2>
	<p>
		Mit einem Konto kannst du Kurzlinks erstellen. Zu jedem Link speichern wir den Code, die Zieladresse, ob es ein
		Wunschname ist, ob er an oder aus ist, ein Ablaufdatum, wenn du eins setzt, wann er erstellt und zuletzt geändert
		wurde, und ob und wie oft er gemeldet wurde. Die Links gehören zu deinem Konto: nur du siehst deine Liste und die
		Zahlen. Wohin ein Kurzlink führt, kann dagegen jeder sehen, der ihn kennt. Die Daten bleiben, bis du den Link oder
		dein Konto löschst; sie stehen auch im Daten-Download der Kontoseite. Rechtsgrundlage ist die Bereitstellung der
		Funktion, die du nutzt (Art. 6 Abs. 1 lit. b DSGVO).
	</p>
	<h3>Aufruf eines Kurzlinks</h3>
	<p>
		Öffnet jemand einen Kurzlink, leitet unser Server ihn zur Zieladresse weiter und zählt den Aufruf. Gespeichert wird
		nur die Zahl der Aufrufe pro Tag, pro Herkunfts-Domain (zum Beispiel „reddit.com“, nur wenn der Browser sie mitschickt,
		nie die ganze Adresse) und die Uhrzeit des letzten Aufrufs, außerdem wie viele Aufrufe von Bots und Link-Vorschauen
		kamen; ob es ein Bot war, erkennen wir an der Browserkennung, die wir nicht speichern. Es gibt dabei keine Cookies und
		keine Daten zu einzelnen Personen. Damit ein Neuladen nicht doppelt zählt, hält der Server die IP-Adresse etwa 30 Sekunden
		im Arbeitsspeicher; gegen Missbrauch wie oben beschrieben etwa 60 Minuten. Sie wird nicht auf die Festplatte
		geschrieben. Rechtsgrundlage ist unser berechtigtes Interesse, Kurzlinks zuverlässig und sicher weiterzuleiten und
		ihren Erstellern zu zeigen, wie oft sie geöffnet werden (Art. 6 Abs. 1 lit. f DSGVO).
	</p>
	<p>
		Nach der Weiterleitung bist du auf der Website des Ziels; dort gilt deren Datenschutzerklärung. Mit „Link prüfen“
		siehst du das Ziel, ohne den Link zu öffnen. Meldest du einen Link, speichern wir nur, dass und wann er gemeldet
		wurde, nichts über dich.
	</p>

	<h2>Cookies und lokaler Speicher</h2>
	<p>
		Diese Website setzt keine Tracking-, Analyse- oder Werbe-Cookies. Es gibt nur technisch notwendige Speicherungen,
		für die keine Einwilligung nötig ist (§ 25 Abs. 2 Nr. 2 TDDDG):
	</p>
	<!-- svelte-ignore a11y_no_noninteractive_tabindex: scrolls sideways on phones, also by keyboard -->
	<div class="table" role="region" aria-label="Einträge im lokalen Speicher" tabindex="0">
		<table>
			<thead>
				<tr><th>Name</th><th>Art</th><th>Zweck</th><th>Dauer</th></tr>
			</thead>
			<tbody>
				<tr>
					<td><code>__Host-session</code></td>
					<td>Cookie</td>
					<td>hält dich angemeldet, nur wenn du dich anmeldest</td>
					<td>bis zur Abmeldung, höchstens 30 Tage nach der letzten Nutzung</td>
				</tr>
				<tr>
					<td><code>theme</code></td>
					<td>lokaler Speicher</td>
					<td>merkt sich, ob du das helle oder dunkle Design gewählt hast</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>games:runs</code></td>
					<td>lokaler Speicher</td>
					<td>nur ohne Konto: Kennung und Schlüssel deiner laufenden Partien, damit sie nach dem Neuladen weitergehen</td>
					<td>bis du ihn im Browser löschst; die Partien selbst löschen wir nach 7 Tagen</td>
				</tr>
				<tr>
					<td><code>snake:best</code></td>
					<td>lokaler Speicher</td>
					<td>nur ohne Konto: dein Snake-Bestwert in diesem Browser</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>quiz:seats</code></td>
					<td>lokaler Speicher</td>
					<td>dein Platz in Quiz-Lobbys (Kennung und Schlüssel), damit du nach dem Neuladen dabei bleibst</td>
					<td>bis du die Lobby verlässt oder sie endet</td>
				</tr>
				<tr>
					<td><code>quiz:name</code>, <code>quiz:muted</code></td>
					<td>lokaler Speicher</td>
					<td>dein zuletzt benutzter Quiz-Name ohne Konto und ob die Quiz-Töne aus sind</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>chess:seats</code></td>
					<td>lokaler Speicher</td>
					<td>dein Platz in privaten Schachpartien (Schlüssel), damit du nach dem Neuladen weiterspielst</td>
					<td>bis du ihn im Browser löschst; die Partien mit Gästen löschen wir 7 Tage nach ihrem Ende</td>
				</tr>
				<tr>
					<td><code>chess:name</code>, <code>chess:muted</code></td>
					<td>lokaler Speicher</td>
					<td>dein zuletzt benutzter Name für Schach ohne Konto und ob die Schach-Töne aus sind</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>pasch:seats</code></td>
					<td>lokaler Speicher</td>
					<td>dein Platz in Pixel-Pasch-Lobbys und -Spielen (Schlüssel), damit du nach dem Neuladen weiterspielst</td>
					<td>bis du ihn im Browser löschst; die Spiele mit Gästen löschen wir 7 Tage nach ihrem Ende</td>
				</tr>
				<tr>
					<td><code>pasch:name</code>, <code>pasch:muted</code></td>
					<td>lokaler Speicher</td>
					<td>dein zuletzt benutzter Name für Pixel-Pasch ohne Konto und ob die Pixel-Pasch-Töne aus sind</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>pasch:one-by-one</code></td>
					<td>lokaler Speicher</td>
					<td>ob die Würfel in Pixel-Pasch nacheinander fallen</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>ships:seats</code></td>
					<td>lokaler Speicher</td>
					<td>dein Platz in Pixel-Ships-Lobbys und -Spielen (Schlüssel), damit du nach dem Neuladen weiterspielst</td>
					<td>bis du ihn im Browser löschst; die Spiele mit Gästen löschen wir 7 Tage nach ihrem Ende</td>
				</tr>
				<tr>
					<td><code>ships:name</code>, <code>ships:muted</code>, <code>ships:setup</code></td>
					<td>lokaler Speicher</td>
					<td>dein zuletzt benutzter Name für Pixel-Ships ohne Konto, ob die Pixel-Ships-Töne aus sind, und deine letzte Flotte mit Kommandant (für „Letzte Aufstellung“)</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>slf:seats</code></td>
					<td>lokaler Speicher</td>
					<td>dein Platz in Lobbys und Spielen von Stadt, Land, Fluss (Schlüssel), damit du nach dem Neuladen weiterspielst</td>
					<td>bis du ihn im Browser löschst oder das Spiel für dich endet</td>
				</tr>
				<tr>
					<td><code>slf:name</code>, <code>slf:muted</code></td>
					<td>lokaler Speicher</td>
					<td>dein zuletzt benutzter Name für Stadt, Land, Fluss ohne Konto und ob die Töne dieses Spiels aus sind</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>kino:seats</code></td>
					<td>lokaler Speicher</td>
					<td>dein Platz in Kino-Räumen (Schlüssel), damit du nach dem Neuladen im Raum bleibst</td>
					<td>bis du den Raum verlässt oder er endet</td>
				</tr>
				<tr>
					<td><code>kino:name</code></td>
					<td>lokaler Speicher</td>
					<td>dein zuletzt benutzter Name im Pixel-Kino ohne Konto</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>kino:youtube</code></td>
					<td>lokaler Speicher</td>
					<td>nur wenn du es wählst: dass du dem Laden von YouTube-Videos zugestimmt hast</td>
					<td>bis du „YouTube ausschalten“ wählst oder ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>slots:muted</code></td>
					<td>lokaler Speicher</td>
					<td>ob die Töne des Pixel-Bandit aus sind</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>giga:muted</code></td>
					<td>lokaler Speicher</td>
					<td>ob die Töne des Giga Pixel-Bandit aus sind</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>blackjack:muted</code></td>
					<td>lokaler Speicher</td>
					<td>ob die Töne bei Pixel-Jack aus sind</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>roulette:muted</code></td>
					<td>lokaler Speicher</td>
					<td>ob die Töne bei Pixellette aus sind</td>
					<td>bis du ihn im Browser löschst</td>
				</tr>
				<tr>
					<td><code>gc:toasted</code></td>
					<td>Sitzungsspeicher</td>
					<td>nur mit Konto: welche Benachrichtigungen schon eingeblendet wurden, damit sie nach dem Neuladen nicht noch einmal erscheinen</td>
					<td>bis du den Tab schließt</td>
				</tr>
				<tr>
					<td><code>__cf_bm</code></td>
					<td>Cookie von Cloudflare</td>
					<td>kann von Cloudflare zur Abwehr automatisierter Angriffe gesetzt werden</td>
					<td>30 Minuten</td>
				</tr>
			</tbody>
		</table>
	</div>
	<p>
		Lädst du im Pixel-Kino YouTube, kann YouTube eigene Daten im Speicher deines Browsers ablegen. Das geschieht nur mit
		deiner Einwilligung (siehe <a href="#pixel-kino">Pixel-Kino</a>).
	</p>

	<h2>Minecraft-Server und Statistiken</h2>
	<p>
		Auf den Minecraft-Seiten zeigen wir Statistiken der Spielerinnen und Spieler unserer Minecraft-Server: den
		Minecraft-Namen, die UUID, den Spielerkopf aus dem Skin, Spielstatistiken und Erfolge, wann jemand auf dem Server
		war (als Sitzungen und Spielzeit je Uhrzeit) sowie Todesnachrichten. Die Daten stammen aus den Spielständen und
		Protokollen der Server. Chatnachrichten, Befehle, IP-Adressen, Positionen und Inventare werden nicht ausgewertet
		und nicht veröffentlicht. Welt-Downloads enthalten keine Spielerdaten.
	</p>
	<p>
		Die Spielerköpfe lädt unser Server bei mc-heads.net anhand der UUID und speichert sie zwischen; dein Browser nimmt
		dabei keine Verbindung zu Dritten auf.
	</p>
	<p>
		Rechtsgrundlage ist unser berechtigtes Interesse und das der Spielergemeinschaft an gemeinsamen Statistiken und
		Bestenlisten (Art. 6 Abs. 1 lit. f DSGVO). Die Daten bleiben sichtbar, solange das Projekt auf der Website steht;
		beendete Projekte bleiben als Rückblick erhalten. Wenn du nicht mehr erscheinen möchtest, schreib uns: wir entfernen
		deine Daten.
	</p>

	<h2>Keine Weitergabe</h2>
	<p>
		Außer an Cloudflare als Dienstleister für die Auslieferung geben wir keine Daten weiter. Lädst du im Pixel-Kino
		YouTube, verbindet sich dein Browser selbst mit Google (siehe oben); wir übermitteln Google nichts. Es gibt keine
		automatisierten Entscheidungen und kein Profiling.
	</p>

	<h2>Deine Rechte</h2>
	<p>Du hast das Recht auf</p>
	<ul>
		<li>Auskunft über deine Daten (Art. 15 DSGVO),</li>
		<li>Berichtigung (Art. 16 DSGVO),</li>
		<li>Löschung (Art. 17 DSGVO),</li>
		<li>Einschränkung der Verarbeitung (Art. 18 DSGVO),</li>
		<li>Datenübertragbarkeit (Art. 20 DSGVO),</li>
		<li>
			Widerspruch gegen Verarbeitungen, die auf unserem berechtigten Interesse beruhen (Art. 21 DSGVO).
		</li>
	</ul>
	<p>
		Für dein Konto geht vieles direkt auf der <a href="/account/">Kontoseite</a>: Daten herunterladen, Einstellungen
		ändern, Konto löschen. Für alles andere schreib an
		<a href="mailto:{OPERATOR.email}">{OPERATOR.email}</a>.
	</p>
	<p>
		Außerdem kannst du dich bei einer Datenschutz-Aufsichtsbehörde beschweren (Art. 77 DSGVO), zum Beispiel bei der für
		uns zuständigen: <a href={AUTHORITY.url} rel="noopener">{AUTHORITY.name}</a>.
	</p>

	<h2>Sicherheit</h2>
	<p>
		Alle Verbindungen sind verschlüsselt (HTTPS). Die Kontodaten liegen in einem abgeschotteten Dienst ohne
		Internetzugang; Passwörter und Wiederherstellungscodes sind nur als Hash gespeichert.
	</p>

	<p class="updated">Stand: {PRIVACY_UPDATED}</p>
</LegalText>
