<script lang="ts">
	import { texts, tr } from '$lib/i18n';
	import { goto } from '$app/navigation';
	import { account, api, errorText } from '$lib/account.svelte';
	import { getGame } from '$lib/games';
	import { CASUAL_TIMES, colorChoices, TOURNAMENT_TIMES, timeLabel } from '$lib/games/chess/board';
	import ChessProfile from '$lib/games/chess/ChessProfile.svelte';
	import { chessSeats, playHref, profileHref, tournamentHref } from '$lib/games/chess/connection.svelte';
	import { RankedQueue } from '$lib/games/chess/queue.svelte';
	import { sounds } from '$lib/games/chess/sounds';
	import type { Overview, RatingRow } from '$lib/games/chess/types';
	import GameShell from '$lib/games/GameShell.svelte';
	import Stat from '$lib/games/Stat.svelte';
	import BandDeco from '$lib/minecraft/BandDeco.svelte';
	import { reveal } from '$lib/minecraft/reveal';

	const game = getGame('chess')!;

	let overview = $state<Overview | null>(null);
	let loadError = $state<string | null>(null);
	let board = $state<RatingRow[] | null>(null);
	const queue = new RankedQueue();
	let now = $state(0);

	let lobbyTime = $state('5+3');
	let lobbyColor = $state<'random' | 'white' | 'black'>('random');
	let code = $state('');
	let cupName = $state('');
	let cupTime = $state('5+3');
	let cupSeeding = $state<'rating' | 'random'>('rating');
	let cupRated = $state(false);
	let cupCode = $state('');
	let busy = $state<string | null>(null);
	let formError = $state<Record<string, string | null>>({});

	const me = $derived(overview?.me ?? null);
	const waited = $derived(queue.status ? queue.status.waited + Math.max(0, now - queue.status.at) : 0);
	const offerLeft = $derived(queue.offer ? Math.max(0, queue.offer.until - now) : 0);

	async function load() {
		try {
			overview = await api<Overview>('chess/me');
			loadError = null;
		} catch (err) {
			loadError = errorText(err);
		}
	}

	$effect(() => {
		void account.user;
		if (!account.ready) return;
		load();
		api<{ players: RatingRow[] }>('chess/leaderboard')
			.then((res) => (board = res.players))
			.catch(() => (board = []));
	});

	// queue figures and the offer countdown tick in the browser
	$effect(() => {
		if (queue.phase === 'idle' || queue.phase === 'closed') return;
		now = performance.now();
		const timer = setInterval(() => (now = performance.now()), 250);
		return () => clearInterval(timer);
	});

	queue.onFound = () => sounds.found();
	queue.onMatched = (gid) => goto(playHref(gid));
	$effect(() => () => queue.stop());

	async function createLobby(event: SubmitEvent) {
		event.preventDefault();
		busy = 'lobby';
		formError.lobby = null;
		try {
			const lobby = await api<{ id: string; token: string }>('chess/lobbies', { time: lobbyTime, color: lobbyColor });
			chessSeats.keep(lobby.id, lobby.token);
			await goto(playHref(lobby.id));
		} catch (err) {
			formError.lobby = errorText(err);
		} finally {
			busy = null;
		}
	}

	function joinCode(event: SubmitEvent, kind: 'game' | 'cup') {
		event.preventDefault();
		const value = (kind === 'game' ? code : cupCode).trim().toUpperCase();
		if (value) goto(kind === 'game' ? playHref(value) : tournamentHref(value));
	}

	async function createCup(event: SubmitEvent) {
		event.preventDefault();
		busy = 'cup';
		formError.cup = null;
		try {
			const cup = await api<{ id: string }>('chess/tournaments', { name: cupName, time: cupTime, rated: cupRated, seeding: cupSeeding });
			await goto(tournamentHref(cup.id));
		} catch (err) {
			formError.cup = errorText(err);
		} finally {
			busy = null;
		}
	}

	const RUNNING = texts({
		casual: ['Deine private Partie', 'Your private game'],
		ranked: ['Deine gewertete Partie', 'Your rated game'],
		tournament: ['Deine Turnierpartie', 'Your tournament game']
	});

	const seconds = (ms: number) => {
		const s = Math.floor(ms / 1000);
		return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
	};
</script>

<svelte:head>
	<title>{tr('Schach', 'Chess')} · Games · mrxmrq</title>
	<meta name="description" content={tr(
			'Online-Schach mit Uhr: gewertete Partien mit Elo, private Lobbys für Freunde und K.-o.-Turniere für bis zu vier.',
			'Online chess with a clock: rated games with Elo, private lobbies for friends and knockout tournaments for up to four.'
		)} />
</svelte:head>

<GameShell {game} eyebrow="Online-Schach" start>
	{#snippet status()}
		{#if me}<Stat label={tr('Deine Wertung', 'Your rating')} value={me.rating} tone={game.tone} />{/if}
		<Stat label={tr('Partien laufen', 'Games running')} value={overview?.playing ?? '–'} />
		<Stat label={tr('Suchen', 'Searching')} value={overview?.searching ?? '–'} />
	{/snippet}

	{#snippet aside()}
		<section class="rules" aria-labelledby="rules-h">
			<h2 id="rules-h" class="eyebrow">Fair Play</h2>
			<ul>
				<li>{tr('Der Server prüft jeden Zug und führt die Uhr. Ergebnisse und Wertung rechnet nur er.', 'The server checks every move and runs the clock. Only it works out results and ratings.')}</li>
				<li>
					{tr(
						'Die Uhr läuft, sobald beide gezogen haben. Für den ersten Zug hast du 60 Sekunden, im Turnier 2 Minuten.',
						'The clock runs once both have moved. You have 60 seconds for the first move, 2 minutes in a tournament.'
					)}
				</li>
				<li>{tr('Wer länger als 60 Sekunden weg ist, während der Gegner wartet, verliert die Partie.', 'Whoever is gone for more than 60 seconds while the opponent waits loses the game.')}</li>
				<li>{tr('Wiederholung, 50-Züge-Regel und zu wenig Material sind automatisch Remis.', 'Repetition, the 50-move rule and insufficient material are draws automatically.')}</li>
			</ul>
			<p class="soft">
				{tr(
					'Nur gewertete Partien verändern deine Elo-Zahl, private und Turnierpartien nicht (außer bei gewerteten Turnieren).',
					'Only rated games change your Elo, private and tournament games don’t (except in rated tournaments).'
				)}
			</p>
		</section>
	{/snippet}

	<div class="modes">
		{#if me?.active.length}
			<div class="box flat running" data-tone="gold">
				{#each me.active as running (running.id)}
					<p>
						<strong>{tr(`${RUNNING[running.mode]} gegen ${running.opponent} läuft.`, `${RUNNING[running.mode]} against ${running.opponent} is on.`)}</strong>
						<a class="btn small" data-tone="grass" href={playHref(running.id)}>{tr('Weiterspielen', 'Continue')}</a>
					</p>
				{/each}
			</div>
		{/if}
		{#if loadError}<p class="box flat" role="alert">{loadError}</p>{/if}

		<section id="gewertet" class="box mode" aria-labelledby="ranked-h">
			<div class="mode-head">
				<h2 id="ranked-h" class="h3">{tr('Gewertet', 'Rated')}</h2>
				<span class="chip">{timeLabel(overview?.ranked ?? '10+5')}</span>
			</div>
			<p class="soft">{tr('Ein Gegner in deiner Stärke, Elo-Wertung. Der Suchbereich wird größer, je länger du wartest.', 'An opponent of your strength, Elo rating. The search range grows the longer you wait.')}</p>
			{#if !account.ready}
				<span class="skeleton line"></span>
			{:else if !account.user}
				<a class="btn" href="/account/">{tr('Anmelden zum Spielen', 'Sign in to play')}</a>
				<p class="soft small">{tr('Gewertete Partien gibt es nur mit Konto, damit deine Wertung dir gehört.', 'Rated games need an account, so your rating belongs to you.')}</p>
			{:else if queue.phase === 'idle' || queue.phase === 'closed'}
				<button class="btn" data-tone="grass" onclick={() => queue.start()}>{tr('Gegner suchen', 'Find an opponent')}</button>
				{#if queue.notice}
					<p class="notice" role="status">
						{queue.notice}
						{#if queue.game}<a href={playHref(queue.game)}>{tr('Zur Partie', 'To the game')}</a>{/if}
						{#if me?.tournament}<a href={tournamentHref(me.tournament)}>{tr('Zum Turnier', 'To the tournament')}</a>{/if}
					</p>
				{/if}
			{:else if queue.phase === 'searching'}
				<div class="search" role="status">
					<span class="spinner" aria-hidden="true"></span>
					<div>
						<p class="strong">{tr('Suche Gegner …', 'Searching …')} <span class="num">{seconds(waited)}</span></p>
						{#if queue.status}
							<p class="soft small">
								{tr('Deine Wertung', 'Your rating')} {queue.status.rating} · {tr('Bereich', 'range')} ±{queue.status.range} · {queue.status.players}
								{queue.status.players === 1 ? tr('Spieler sucht', 'player searching') : tr('Spieler suchen', 'players searching')}
							</p>
						{/if}
						{#if queue.reconnecting}<p class="soft small">{tr('Verbindung weg, verbinde neu …', 'Connection lost, reconnecting …')}</p>{/if}
						{#if queue.notice}<p class="soft small">{queue.notice}</p>{/if}
					</div>
					<button class="btn small" onclick={() => queue.stop()}>{tr('Abbrechen', 'Cancel')}</button>
				</div>
			{:else if (queue.phase === 'offer' || queue.phase === 'accepted') && queue.offer}
				<div class="found" role="alertdialog" aria-labelledby="found-h">
					<p id="found-h" class="strong">{tr('Gegner gefunden:', 'Opponent found:')} {queue.offer.opponent.name} ({queue.offer.opponent.rating})</p>
					<div class="countdown" aria-hidden="true"><span style:width="{(offerLeft / 15_000) * 100}%"></span></div>
					{#if queue.phase === 'offer'}
						<div class="actions">
							<button class="btn" data-tone="grass" onclick={() => queue.accept()}>{tr('Annehmen', 'Accept')} ({Math.ceil(offerLeft / 1000)})</button>
							<button class="btn small" onclick={() => queue.decline()}>{tr('Ablehnen', 'Decline')}</button>
						</div>
					{:else}
						<p class="soft">{tr(`Angenommen, warte auf ${queue.offer.opponent.name} …`, `Accepted, waiting for ${queue.offer.opponent.name} …`)}</p>
					{/if}
				</div>
			{:else if queue.phase === 'matched'}
				<p class="strong" role="status">{tr('Los geht’s …', 'Here we go …')}</p>
			{/if}
		</section>

		<section class="box mode" aria-labelledby="private-h">
			<div class="mode-head">
				<h2 id="private-h" class="h3">{tr('Mit Freunden', 'With friends')}</h2>
				<span class="chip">{tr('ohne Wertung', 'unrated')}</span>
			</div>
			<p class="soft">{tr('Lobby öffnen, Link schicken, losspielen. Dein Gegner braucht kein Konto.', 'Open a lobby, send the link, start playing. Your opponent needs no account.')}</p>
			{#if account.user}
				<form class="form" onsubmit={createLobby}>
					<label>
						<span>{tr('Bedenkzeit', 'Time control')}</span>
						<select class="input" bind:value={lobbyTime}>
							{#each CASUAL_TIMES as key (key)}<option value={key}>{timeLabel(key)}</option>{/each}
						</select>
					</label>
					<label>
						<span>{tr('Du spielst', 'You play')}</span>
						<select class="input" bind:value={lobbyColor}>
							{#each colorChoices() as [value, text] (value)}<option {value}>{text}</option>{/each}
						</select>
					</label>
					<button class="btn" data-tone={game.tone} disabled={busy === 'lobby'}>{tr('Lobby erstellen', 'Create lobby')}</button>
					{#if formError.lobby}<p class="error" role="alert">{formError.lobby}</p>{/if}
				</form>
			{:else if account.ready}
				<p class="soft small">
					{tr('Zum Erstellen brauchst du ein', 'To create one you need an')} <a href="/account/">{tr('Konto', 'account')}</a>{tr(', beitreten geht auch so.', '; joining works without.')}
				</p>
			{/if}
			<form class="form code" onsubmit={(e) => joinCode(e, 'game')}>
				<label>
					<span>{tr('Einladungscode', 'Invite code')}</span>
					<input class="input" bind:value={code} maxlength="8" placeholder="z. B. K7QH2M" autocomplete="off" spellcheck="false" />
				</label>
				<button class="btn small" disabled={!code.trim()}>{tr('Beitreten', 'Join')}</button>
			</form>
		</section>

		<section class="box mode" aria-labelledby="puzzles-h">
			<div class="mode-head">
				<h2 id="puzzles-h" class="h3">{tr('Puzzles', 'Puzzles')}</h2>
				<span class="chip">{tr('Matt in 1, 2 und 3', 'Mate in 1, 2 and 3')}</span>
			</div>
			<p class="soft">
				{tr(
					'Finde den besten Zug: das Puzzle des Tages für alle, gewertete Puzzles auf dem Pfad von Holz bis Netherit, Puzzle Rush gegen die Uhr und klassische Mattbilder.',
					'Find the best move: the puzzle of the day for everyone, rated puzzles on the path from Wood to Netherite, Puzzle Rush against the clock and classic mates.'
				)}
			</p>
			<a class="btn" data-tone={game.tone} href="/games/chess/puzzles/">{tr('Puzzles lösen', 'Solve puzzles')}</a>
		</section>

		<section class="box mode" aria-labelledby="cup-h">
			<div class="mode-head">
				<h2 id="cup-h" class="h3">{tr('Turnier', 'Tournament')}</h2>
				<span class="chip">{tr('2 bis 4 Spieler', '2 to 4 players')}</span>
			</div>
			<p class="soft">
				{tr(
					'K.-o.-System mit Halbfinale, Finale und Spiel um Platz 3. Bei drei Spielern hat der Erste der Setzliste ein Freilos.',
					'Knockout with semi-finals, final and a third-place match. With three players the top seed gets a bye.'
				)}
			</p>
			{#if me?.tournament}
				<a class="btn" data-tone="grass" href={tournamentHref(me.tournament)}>{tr('Zu deinem Turnier', 'To your tournament')}</a>
			{:else if account.user}
				<form class="form" onsubmit={createCup}>
					<label class="wide">
						<span>{tr('Name', 'Name')}</span>
						<input class="input" bind:value={cupName} required minlength="2" maxlength="40" placeholder={tr('Freitagsturnier', 'Friday tournament')} />
					</label>
					<label>
						<span>{tr('Bedenkzeit', 'Time control')}</span>
						<select class="input" bind:value={cupTime}>
							{#each TOURNAMENT_TIMES as key (key)}<option value={key}>{timeLabel(key)}</option>{/each}
						</select>
					</label>
					<label>
						<span>{tr('Setzliste', 'Seeding')}</span>
						<select class="input" bind:value={cupSeeding}>
							<option value="rating">{tr('nach Wertung', 'by rating')}</option>
							<option value="random">{tr('ausgelost', 'drawn by lot')}</option>
						</select>
					</label>
					<label class="check">
						<input type="checkbox" bind:checked={cupRated} />
						<span>{tr('zählt für die Elo-Wertung', 'counts for the Elo rating')}</span>
					</label>
					<button class="btn" data-tone={game.tone} disabled={busy === 'cup'}>{tr('Turnier erstellen', 'Create tournament')}</button>
					{#if formError.cup}<p class="error" role="alert">{formError.cup}</p>{/if}
				</form>
				<form class="form code" onsubmit={(e) => joinCode(e, 'cup')}>
					<label>
						<span>{tr('Turniercode', 'Tournament code')}</span>
						<input class="input" bind:value={cupCode} maxlength="8" autocomplete="off" spellcheck="false" />
					</label>
					<button class="btn small" disabled={!cupCode.trim()}>{tr('Ansehen', 'View')}</button>
				</form>
			{:else if account.ready}
				<p class="soft small">
					{tr('Turniere gibt es mit', 'Tournaments come with an')} <a href="/account/">{tr('Konto', 'account')}</a>{tr(
						', damit Ergebnisse und Plätze dir gehören.',
						', so results and places belong to you.'
					)}
				</p>
			{/if}
		</section>
	</div>
</GameShell>

<section id="bestenlisten" class="band teeth" aria-labelledby="boards-h">
	<div class="wrap">
		<div class="band-head" use:reveal>
			<div>
				<h2 id="boards-h" class="h-band">{tr('Rangliste', 'Ranking')}</h2>
				<p class="soft">{tr('Elo aus gewerteten Partien. Gleichstand: mehr Partien zuerst.', 'Elo from rated games. Tie: more games first.')}</p>
			</div>
		</div>
		<div class="box ranking" use:reveal={false}>
			{#if !board}
				<span class="skeleton line"></span>
			{:else if !board.length}
				<p class="soft">{tr('Noch hat niemand eine gewertete Partie beendet. Sei die erste Zeile!', 'Nobody has finished a rated game yet. Be the first row!')}</p>
			{:else}
				<table>
					<thead>
						<tr><th scope="col">#</th><th scope="col">{tr('Name', 'Name')}</th><th scope="col">Elo</th><th scope="col">{tr('Partien', 'Games')}</th><th scope="col" class="wide-only"
								>{tr('S / R / N', 'W / D / L')}</th
							><th scope="col" class="wide-only">{tr('Beste', 'Best')}</th></tr>
					</thead>
					<tbody>
						{#each board as row, i (row.name)}
							<tr class:me={row.name === account.user?.name}>
								<td class="num rank" class:top={i === 0}>{i + 1}</td>
								<td><a href={profileHref(row.name)}>{row.name}</a></td>
								<td class="num">{row.rating}</td>
								<td class="num">{row.games}</td>
								<td class="num wide-only">{row.wins} / {row.draws} / {row.losses}</td>
								<td class="num wide-only">{row.peak}</td>
							</tr>
						{/each}
					</tbody>
				</table>
			{/if}
		</div>
	</div>
</section>

<section id="statistik" class="band teeth" data-tone={game.tone} aria-labelledby="stats-h">
	<BandDeco seed={81} count={5} />
	<div class="wrap">
		<div class="band-head" use:reveal>
			<div>
				<h2 id="stats-h" class="h-band">{tr('Deine Statistik', 'Your statistics')}</h2>
				<p class="soft">{tr('Wertung, Bilanz, Turnierplätze und deine letzten Partien', 'Rating, record, tournament places and your last games')}</p>
			</div>
		</div>
		{#if me}
			<ChessProfile profile={me} />
		{:else if account.ready && !account.user}
			<div class="box flat" use:reveal>
				<p>{tr('Mit einem Konto bekommst du eine Elo-Wertung, eine Bilanz und deine Partien zum Nachspielen.', 'With an account you get an Elo rating, a record and your games to replay.')}</p>
				<a class="btn small" href="/account/">{tr('Zum Konto', 'To your account')}</a>
			</div>
		{:else}
			<span class="skeleton line"></span>
		{/if}
	</div>
</section>

<style>
	.modes {
		display: grid;
		gap: 16px;
		width: min(100%, 760px);
	}

	.running p {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 4px 12px;
		margin: 0;
	}

	.running .btn {
		margin-block: 0 8px;
	}

	.mode {
		display: grid;
		gap: 10px;
		margin-block: 2px 8px;
	}

	.mode p {
		margin: 0;
	}

	.mode-head {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
	}

	.h3 {
		margin: 0;
		font-family: var(--font-display);
		font-size: var(--pix-3);
		line-height: 28px;
		text-transform: uppercase;
	}

	.strong {
		font-weight: 800;
	}

	.small:not(.btn) {
		font-size: 0.85rem;
	}

	.mode > .btn {
		justify-self: start;
		margin-block: 0 8px;
	}

	.form {
		display: flex;
		flex-wrap: wrap;
		align-items: flex-end;
		gap: 8px 14px;
	}

	.form label {
		display: grid;
		gap: 4px;
		font-size: 0.85rem;
		font-weight: 800;
	}

	.form .wide {
		flex-basis: 100%;
	}

	.form .wide .input {
		width: min(100%, 360px);
	}

	.form .input {
		margin: 2px;
	}

	.form .btn {
		margin-block: 0 8px;
	}

	.form .check {
		padding-bottom: 12px;
	}

	.code {
		padding-top: 10px;
		border-top: 2px solid color-mix(in srgb, var(--ink) 12%, transparent);
	}

	.code .input {
		width: 170px;
		text-transform: uppercase;
	}

	.error {
		flex-basis: 100%;
		margin: 0;
		color: var(--redstone);
		font-weight: 700;
	}

	.notice {
		font-weight: 700;
	}

	.notice a {
		margin-left: 6px;
		text-decoration: underline 2px;
	}

	.search {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 10px 16px;
	}

	.search > div {
		flex: 1;
		min-width: 200px;
	}

	.search .btn {
		margin-block: 0 8px;
	}

	/* a square that walks around a 3 × 3 ring, like a pixel loading indicator */
	.spinner {
		position: relative;
		width: 24px;
		height: 24px;
		background:
			linear-gradient(var(--emerald) 0 0) 0 0 / 8px 8px no-repeat,
			color-mix(in srgb, var(--emerald) 25%, transparent);
		animation: walk 1.2s steps(1) infinite;
	}

	@keyframes walk {
		0% { background-position: 0 0; }
		12.5% { background-position: 8px 0; }
		25% { background-position: 16px 0; }
		37.5% { background-position: 16px 8px; }
		50% { background-position: 16px 16px; }
		62.5% { background-position: 8px 16px; }
		75% { background-position: 0 16px; }
		87.5% { background-position: 0 8px; }
	}

	.found {
		display: grid;
		gap: 10px;
	}

	.countdown {
		height: 10px;
		background: var(--paper-2);
		box-shadow: var(--outline-thin);
		margin: 2px;
	}

	.countdown span {
		display: block;
		height: 100%;
		background: var(--gold);
	}

	.actions {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0 6px;
	}

	.actions .btn {
		margin-block: 0 8px;
	}

	.line {
		display: block;
		height: 44px;
	}

	/* not possible right now: clearly not clickable */
	.modes .btn:disabled {
		cursor: default;
		filter: grayscale(1);
		opacity: 0.55;
		transform: none;
	}


	.rules ul {
		display: grid;
		gap: 10px;
		margin: 0 0 12px;
		padding-left: 1.1em;
		font-weight: 600;
	}

	.rules p {
		margin: 0;
		font-weight: 600;
	}

	.ranking table {
		width: 100%;
		border-collapse: collapse;
	}

	.ranking th {
		padding: 6px 8px;
		font-size: 0.78rem;
		font-weight: 800;
		text-align: left;
		text-transform: uppercase;
		opacity: 0.75;
	}

	.ranking td {
		padding: 8px;
		border-top: 2px solid color-mix(in srgb, var(--ink) 10%, transparent);
		font-weight: 700;
	}

	.ranking td a {
		text-decoration: underline 2px;
		text-underline-offset: 3px;
	}

	.ranking tr.me td {
		background: color-mix(in srgb, var(--emerald) 22%, transparent);
	}

	.rank {
		width: 3ch;
	}

	.rank.top {
		color: var(--on-tone);
		background: var(--gold);
		text-align: center;
	}

	@media (max-width: 560px) {
		.wide-only {
			display: none;
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.spinner {
			animation: none;
		}
	}
</style>
