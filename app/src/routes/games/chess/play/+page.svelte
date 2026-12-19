<script lang="ts">
	import { texts, tr } from '$lib/i18n';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { untrack } from 'svelte';
	import { account, api, errorText } from '$lib/account.svelte';
	import { getGame } from '$lib/games';
	import Board from '$lib/games/chess/Board.svelte';
	import {
		CASUAL_TIMES,
		captured,
		clockText,
		colorChoices,
		kingSquare,
		MODE_LABELS,
		outcomeFor,
		parseFen,
		positions,
		resultText,
		squareIndex,
		timeLabel
	} from '$lib/games/chess/board';
	import { analysisHref } from '$lib/games/chess/analysis';
	import { ChessConnection, chessSeats, playHref, tournamentHref } from '$lib/games/chess/connection.svelte';
	import MoveList from '$lib/games/chess/MoveList.svelte';
	import PlayerBar from '$lib/games/chess/PlayerBar.svelte';
	import { isMuted, setMuted, sounds } from '$lib/games/chess/sounds';
	import type { Color, GameView, LobbyInfo } from '$lib/games/chess/types';
	import GameShell from '$lib/games/GameShell.svelte';
	import MediaToggle from '$lib/games/MediaToggle.svelte';
	import Stat from '$lib/games/Stat.svelte';
	import StakePicker from '$lib/gamecenter/StakePicker.svelte';
	import { coins } from '$lib/gamecenter/texts';

	const game = getGame('chess')!;
	const NAME_KEY = 'chess:name';

	let id = $state<string | null>(null);
	let conn = $state<ChessConnection | null>(null);
	/** what an invitation shows to someone without a seat */
	let info = $state<LobbyInfo | null>(null);
	let problem = $state<string | null>(null);
	/** a finished game that is no longer live, from /api/chess/games/<id> */
	let past = $state<GameView | null>(null);
	let name = $state('');
	let joining = $state(false);
	let joinError = $state<string | null>(null);
	/** ply on the board while browsing old moves (null: the current position) */
	let shown = $state<number | null>(null);
	let now = $state(0);
	let muted = $state(false);
	let copied = $state(false);
	let confirmResign = $state(false);
	let resultOpen = $state(true);
	let boardSize = $state(0);

	const view = $derived(past ?? conn?.game ?? null);
	const lobby = $derived(past ? null : (conn?.lobby ?? null));
	const me = $derived<Color | null>(view?.you ?? null);
	const bottom = $derived<Color>(me ?? 'white');
	const top = $derived<Color>(bottom === 'white' ? 'black' : 'white');
	const active = $derived(view?.status === 'active');
	const ply = $derived(view ? Math.min(shown ?? view.position.ply, view.position.ply) : 0);
	const live = $derived(!!view && ply === view.position.ply);
	const history = $derived(view ? positions(view.position.uci) : []);
	const board = $derived(view ? (live ? parseFen(view.position.fen) : history[ply]) : []);
	const lastMove = $derived.by<[number, number] | null>(() => {
		const uci = view && ply > 0 ? view.position.uci[ply - 1] : null;
		return uci ? [squareIndex(uci.slice(0, 2)), squareIndex(uci.slice(2, 4))] : null;
	});
	const inCheck = $derived(view && live && view.position.check ? kingSquare(board, view.position.turn) : null);
	const legal = $derived(view && live && active && !past ? view.position.legal : []);
	const myTurn = $derived(active && me !== null && view?.position.turn === me);
	const since = $derived(now && conn ? Math.max(0, now - conn.at) : 0);
	const result = $derived(view && !active ? resultText(view) : null);
	const opponentName = $derived(view && me ? view[me === 'white' ? 'black' : 'white'].name : '');

	function clockOf(color: Color): number | null {
		if (!view) return null;
		const side = view[color];
		if (side.clock === null) return null;
		return view.running === color && !past ? side.clock - since : side.clock;
	}

	function material(color: Color) {
		return board.length ? captured(board, color) : { pieces: [], lead: 0 };
	}

	// the game comes from ?game= (only known in the browser: the page is prerendered); a rematch
	// changes it without leaving the page
	$effect(() => {
		if (!account.ready) return;
		const gid = page.url.searchParams.get('game')?.trim().toUpperCase() ?? '';
		return untrack(() => open(gid));
	});

	function open(gid: string) {
		muted = isMuted();
		id = gid || null;
		conn = null;
		past = null;
		info = null;
		problem = null;
		shown = null;
		resultOpen = true;
		confirmResign = false;
		if (!gid) {
			problem = tr('Hier fehlt der Code der Partie.', 'The game’s code is missing here.');
			return;
		}
		try {
			name = localStorage.getItem(NAME_KEY) ?? '';
		} catch {
			name = '';
		}
		const token = chessSeats.get(gid);
		if (token || account.user) connect(gid, token);
		else loadInfo(gid);
		return () => conn?.disconnect();
	}

	function connect(gid: string, token: string | null) {
		const connection = new ChessConnection(gid, token);
		connection.onGame = onGame;
		connection.onRematch = (next) => {
			const seat = chessSeats.get(gid);
			if (seat) chessSeats.keep(next, seat);
			goto(playHref(next));
		};
		connection.connect();
		conn = connection;
	}

	async function loadInfo(gid: string) {
		try {
			info = await api<LobbyInfo>(`chess/lobbies/${encodeURIComponent(gid)}`);
		} catch (err) {
			problem = errorText(err);
		}
	}

	// not seated here: maybe an open invitation; a finished game: shown from the API
	$effect(() => {
		const c = conn;
		if (!c?.closed || !id) return;
		const gid = id;
		if (c.finished) {
			const token = chessSeats.get(gid);
			api<{ game: GameView }>(`chess/games/${encodeURIComponent(gid)}`, undefined, token ? { 'x-chess-token': token } : {})
				.then((res) => (past = res.game))
				.catch((err) => (problem = errorText(err)));
		} else if (!c.game && !c.lobby) {
			untrack(() => loadInfo(gid));
		}
	});

	// the clocks and countdowns tick in the browser between two states of the server
	$effect(() => {
		if (!active || past) return;
		now = performance.now();
		const timer = setInterval(() => (now = performance.now()), 100);
		return () => clearInterval(timer);
	});

	function onGame(next: GameView, previous: GameView | null) {
		if (!previous) {
			if (next.status === 'active' && next.position.ply === 0) sounds.start();
			return;
		}
		if (next.position.ply > previous.position.ply) {
			const san = next.position.san.at(-1) ?? '';
			if (san.includes('+') || san.includes('#')) sounds.check();
			else if (san.includes('x')) sounds.capture();
			else sounds.move();
			if (shown !== null && shown >= previous.position.ply) shown = null; // follow the game if at the end
		}
		if (previous.status === 'active' && next.status !== 'active') {
			resultOpen = true;
			confirmResign = false;
			const outcome = next.you ? outcomeFor(next.result, next.you) : null;
			if (outcome === 'win') sounds.win();
			else if (outcome === 'loss') sounds.loss();
			else sounds.draw();
		}
		const theirs = next.you === 'white' ? 'black' : 'white';
		if (next.drawOffer && next.drawOffer !== next.you && previous.drawOffer !== next.drawOffer) sounds.offer();
		if (next.rematch && next.you && next.rematch[theirs] && !previous.rematch?.[theirs]) sounds.offer();
	}

	async function join(event: SubmitEvent) {
		event.preventDefault();
		if (!id) return;
		joining = true;
		joinError = null;
		try {
			const seat = await api<{ token: string }>(`chess/lobbies/${encodeURIComponent(id)}/join`, { name: account.user ? null : name });
			chessSeats.keep(id, seat.token);
			try {
				if (!account.user) localStorage.setItem(NAME_KEY, name);
			} catch {
				// remembering the name is only a convenience
			}
			info = null;
			connect(id, seat.token);
		} catch (err) {
			joinError = errorText(err);
		} finally {
			joining = false;
		}
	}

	function send(type: string, extra: Record<string, unknown> = {}) {
		conn?.send({ type, ...extra });
	}

	async function leaveLobby() {
		send('leave');
		if (id) chessSeats.keep(id, null);
		await goto('/games/chess/');
	}

	async function copyInvite() {
		if (!id) return;
		try {
			await navigator.clipboard.writeText(`${location.origin}${playHref(id)}`);
			copied = true;
			setTimeout(() => (copied = false), 2000);
		} catch {
			copied = false;
		}
	}

	function toggleSound() {
		muted = !muted;
		setMuted(muted);
	}

	function onkeydown(event: KeyboardEvent) {
		if (!view || (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight')) return;
		if ((event.target as HTMLElement).closest('input, select, textarea, [role="grid"]')) return;
		event.preventDefault();
		const at = ply + (event.key === 'ArrowLeft' ? -1 : 1);
		shown = Math.max(0, Math.min(view.position.ply, at));
	}

	const COLOR_TEXT: Record<string, string> = texts({ white: ['Weiß', 'white'], black: ['Schwarz', 'black'], random: ['Zufall', 'a random colour'] });
</script>

<svelte:window {onkeydown} />

<svelte:head>
	<title>{myTurn ? tr('● Du bist am Zug · ', '● Your move · ') : ''}{tr('Schach', 'Chess')} · mrxmrq</title>
	<meta name="robots" content="noindex" />
</svelte:head>

<GameShell
	{game}
	eyebrow={view
		? `${MODE_LABELS[view.mode]}${view.mode === 'tournament' && view.rated ? tr(' · gewertet', ' · rated') : ''}${view.armageddon ? ' · Armageddon' : ''}`
		: lobby
			? `Lobby ${lobby.id}`
			: tr('Online-Schach', 'Online chess')}
	jumps={false}
	fullscreen={!!view}
>
	{#snippet status()}
		{#if view?.timeControl}
			<Stat label={tr('Bedenkzeit', 'Time control')} value={`${view.timeControl.base.white / 60000}+${view.timeControl.inc / 1000}`} />
		{/if}
		{#if view}<Stat label={tr('Zug', 'Move')} value={Math.floor(view.position.ply / 2) + 1} />{/if}
		{#if view?.stake}<Stat label="Pot" value={coins(view.pot ?? view.stake * 2)} tone="gold" />{/if}
		<MediaToggle kind="sound" on={!muted} onclick={toggleSound} />
	{/snippet}

	<div class="play">
		{#if problem}
			<div class="box flat note" role="alert">
				<p class="strong">{problem}</p>
				<a class="btn small" data-tone={game.tone} href="/games/chess/">{tr('Zur Schach-Übersicht', 'To the chess overview')}</a>
			</div>
		{:else if info && !view && !lobby}
			{@render invitation(info)}
		{:else if conn?.closed && !view && !lobby && !info}
			<div class="box flat note" role="alert">
				<p class="strong">{conn.closed}</p>
				<a class="btn small" data-tone={game.tone} href="/games/chess/">{tr('Zur Schach-Übersicht', 'To the chess overview')}</a>
			</div>
		{:else if lobby}
			{@render waitingRoom(lobby)}
		{:else if view}
			{@render arena(view)}
		{:else}
			<div class="loading" aria-busy="true" aria-label={tr('Verbinde', 'Connecting')}><span class="skeleton"></span></div>
		{/if}
	</div>
</GameShell>

{#snippet invitation(invite: LobbyInfo)}
	<section class="box panel">
		{#if invite.status === 'open'}
			<p class="eyebrow">{tr('Einladung', 'Invitation')}</p>
			<h2 class="title">{tr(`${invite.host} fordert dich heraus`, `${invite.host} challenges you`)}</h2>
			<p class="soft">
				{timeLabel(invite.time ?? 'none')} · {tr(
					`${invite.host} spielt ${COLOR_TEXT[invite.color ?? 'random']} · privat, ohne Wertung`,
					`${invite.host} plays ${COLOR_TEXT[invite.color ?? 'random']} · private, unrated`
				)}
			</p>
			{#if invite.stake}
				<p class="stake-note">
					{invite.stake < 0
						? tr('Hier wird um einen eigenen Pot gespielt: jeder gibt, was er will.', 'This one is played for a custom pot: everyone puts in what they like.')
						: tr(`Hier wird um ${coins(invite.stake)} Coins pro Spieler gespielt.`, `This game is played for ${coins(invite.stake)} coins per player.`)}
					{#if !account.user}<a href="/account/">{tr('Dafür brauchst du ein Konto →', 'You need an account for that →')}</a>{/if}
				</p>
			{/if}
			<form class="join" onsubmit={join}>
				{#if account.user}
					<p class="soft small">{tr('Du spielst als', 'You play as')} <strong>{account.user.name}</strong>.</p>
				{:else}
					<label>
						<span>{tr('Dein Name', 'Your name')}</span>
						<input class="input" bind:value={name} required minlength="2" maxlength="16" autocomplete="nickname" />
					</label>
				{/if}
				<button class="btn" data-tone="grass" disabled={joining}>{tr('Annehmen', 'Accept')}</button>
				{#if joinError}<p class="error" role="alert">{joinError}</p>{/if}
			</form>
			{#if !account.user}
				<p class="soft small">
					{tr('Ohne Konto spielst du als Gast. Gewertete Partien und Turniere gibt es mit', 'Without an account you play as a guest. Rated games and tournaments come with an')}
					<a href="/account/">{tr('Konto', 'account')}</a>.
				</p>
			{/if}
		{:else if invite.status === 'full'}
			<h2 class="title">{tr('Die Lobby ist schon voll', 'The lobby is already full')}</h2>
			<p class="soft">{tr(`${invite.host} hat schon einen Gegner.`, `${invite.host} already has an opponent.`)}</p>
		{:else}
			<h2 class="title">{tr('Diese Partie ist privat', 'This game is private')}</h2>
			<p class="soft">{tr('Nur die beiden Spieler können sie sehen.', 'Only the two players can see it.')}</p>
		{/if}
		<a class="btn small" href="/games/chess/">{tr('Zur Schach-Übersicht', 'To the chess overview')}</a>
	</section>
{/snippet}

{#snippet waitingRoom(l: NonNullable<typeof lobby>)}
	{@const host = l.you === 'host'}
	<section class="box panel">
		<p class="eyebrow">{tr('Private Lobby · ohne Wertung', 'Private lobby · unrated')}</p>
		<h2 class="title">
			{#if host}{l.guest ? tr(`${l.guest.name} ist da`, `${l.guest.name} is here`) : tr('Warte auf deinen Gegner', 'Waiting for your opponent')}{:else}{tr(
					`Partie gegen ${l.host.name}`,
					`Game against ${l.host.name}`
				)}{/if}
		</h2>

		{#if host}
			<div class="invite">
				<p class="code">Code <span class="num">{l.id}</span></p>
				<button class="btn small" data-tone={game.tone} onclick={copyInvite}>{copied ? tr('Link kopiert ✓', 'Link copied ✓') : tr('Einladungslink kopieren', 'Copy invite link')}</button>
			</div>
		{/if}

		<div class="settings">
			<label>
				<span>{tr('Bedenkzeit', 'Time control')}</span>
				<select class="input" value={l.time} disabled={!host} onchange={(e) => send('settings', { time: e.currentTarget.value })}>
					{#each CASUAL_TIMES as key (key)}<option value={key}>{timeLabel(key)}</option>{/each}
				</select>
			</label>
			<fieldset>
				<legend>{host ? tr('Du spielst', 'You play') : tr(`${l.host.name} spielt`, `${l.host.name} plays`)}</legend>
				<div class="choices">
					{#each colorChoices() as [value, text] (value)}
						<label class="choice" class:on={l.color === value}>
							<input
								class="visually-hidden"
								type="radio"
								name="color"
								{value}
								checked={l.color === value}
								disabled={!host}
								onchange={() => send('settings', { color: value })}
							/>
							{text}
						</label>
					{/each}
				</div>
			</fieldset>
		</div>
		{#if host || l.stake}
			<StakePicker
				stake={l.stake}
				stakes={l.stakes}
				seats={2}
				{host}
				hasGuest={!!l.guest?.guest}
				players={[
					{ name: l.host.name, pledge: l.pledges?.host ?? 0, you: l.you === 'host' },
					...(l.guest ? [{ name: l.guest.name, pledge: l.pledges?.guest ?? 0, you: l.you === 'guest' }] : [])
				]}
				onchange={(stake) => send('settings', { stake })}
				onpledge={(amount) => send('pledge', { amount })}
			/>
		{/if}

		<ul class="seats">
			<li>
				<span class="dot" class:on={l.host.connected}></span>
				<strong>{l.host.name}</strong> <span class="soft">Host</span>
			</li>
			<li>
				{#if l.guest}
					<span class="dot" class:on={l.guest.connected}></span>
					<strong>{l.guest.name}</strong>
					{#if l.guest.guest}<span class="soft">{tr('Gast', 'Guest')}</span>{/if}
					<span class="chip" class:ready={l.ready}>{l.ready ? tr('Bereit', 'Ready') : tr('Noch nicht bereit', 'Not ready yet')}</span>
					{#if host}<button class="link" onclick={() => send('kick')}>{tr('Entfernen', 'Remove')}</button>{/if}
				{:else}
					<span class="dot"></span><span class="soft">{tr('Noch frei, schick deinem Gegner den Link oder den Code.', 'Still free, send your opponent the link or the code.')}</span>
				{/if}
			</li>
		</ul>

		<div class="actions">
			{#if host}
				<button class="btn" data-tone="grass" disabled={!l.guest || !l.ready || !l.guest.connected} onclick={() => send('start')}>{tr('Partie starten', 'Start game')}</button>
				<button class="btn small" onclick={() => send('close')}>{tr('Lobby schließen', 'Close lobby')}</button>
			{:else}
				<button class="btn" data-tone={l.ready ? 'gold' : 'grass'} onclick={() => send('ready', { ready: !l.ready })}>
					{l.ready ? tr('Doch nicht bereit', 'Not ready after all') : tr('Bereit', 'Ready')}
				</button>
				<button class="btn small" onclick={leaveLobby}>{tr('Lobby verlassen', 'Leave lobby')}</button>
			{/if}
		</div>
		<p class="message" role="status">
			{#if conn?.status === 'reconnecting'}{tr('Verbindung weg, verbinde neu …', 'Connection lost, reconnecting …')}{:else if conn?.error}{conn.error}{:else if host && l.guest && !l.ready}{tr(
				`Sobald ${l.guest.name} bereit ist, kannst du starten.`,
				`As soon as ${l.guest.name} is ready, you can start.`
			)}{:else if !host && l.ready}{tr(`Warte, bis ${l.host.name} startet …`, `Waiting for ${l.host.name} to start …`)}{/if}
		</p>
	</section>
{/snippet}

{#snippet arena(v: GameView)}
	<div class="arena">
		<div class="status box flat" class:mine={myTurn} role="status" aria-live="polite">
			{#if past || !active}
				<p class="strong">{result?.title}</p>
				<p class="soft">{result?.reason}</p>
			{:else if conn?.status === 'reconnecting'}
				<p class="strong warn">{tr('Verbindung weg, verbinde neu …', 'Connection lost, reconnecting …')}</p>
				<p class="soft">{tr('Deine Uhr läuft weiter.', 'Your clock keeps running.')}</p>
			{:else if me === null}
				<p class="strong">{tr('Du schaust zu', 'You’re watching')}</p>
				<p class="soft">
					{tr(
						`${v.position.turn === 'white' ? v.white.name : v.black.name} ist am Zug.`,
						`${v.position.turn === 'white' ? v.white.name : v.black.name} to move.`
					)}
				</p>
			{:else if v.opponentGrace !== null}
				<p class="strong warn">{tr(`${opponentName} ist nicht mehr verbunden`, `${opponentName} is no longer connected`)}</p>
				<p class="soft">
					{tr(`Kommt ${opponentName} nicht zurück, gewinnst du in`, `If ${opponentName} doesn’t come back, you win in`)}
					<span class="num">{clockText(Math.max(0, v.opponentGrace - since)).replace(/\.\d$/, '')}</span>.
				</p>
			{:else if v.firstMove !== null}
				<p class="strong">{myTurn ? tr('Dein erster Zug', 'Your first move') : tr(`${opponentName} macht den ersten Zug`, `${opponentName} makes the first move`)}</p>
				<p class="soft">
					{tr('Noch', 'Still')} <span class="num">{Math.ceil(Math.max(0, v.firstMove - since) / 1000)}</span> s{v.mode === 'tournament'
						? tr(', sonst ist die Partie verloren.', ', or the game is lost.')
						: tr(', sonst wird die Partie abgebrochen.', ', or the game is aborted.')}
				</p>
			{:else}
				<p class="strong">{myTurn ? tr('Du bist am Zug', 'Your move') : tr(`${opponentName} ist am Zug`, `${opponentName} to move`)}</p>
				{#if v.position.check}<p class="soft">{tr('Schach!', 'Check!')}</p>{:else if !live}<p class="soft">{tr('Du siehst eine frühere Stellung.', 'You’re looking at an earlier position.')}</p>{/if}
			{/if}
			{#if conn?.error && !past}<p class="error">{conn.error}</p>{/if}
		</div>

		<div class="board-col" style:--board={boardSize ? `${boardSize}px` : '100%'}>
			<PlayerBar
				side={v[top]}
				color={top}
				clock={clockOf(top)}
				running={v.running === top}
				toMove={active && v.position.turn === top}
				taken={material(top).pieces}
				lead={material(top).lead}
				outcome={!active ? outcomeFor(v.result, top) : null}
			/>
			<div class="board-wrap">
				<Board {board} orientation={bottom} {legal} {lastMove} check={inCheck} bind:size={boardSize} onmove={(uci) => conn?.move(uci)} />
				{#if result && resultOpen}
					<div class="result" data-tone={me && outcomeFor(v.result, me) === 'win' ? 'grass' : me && outcomeFor(v.result, me) === 'loss' ? 'redstone' : 'gold'}>
						<p class="eyebrow">{result.reason}</p>
						<h2 class="title">{result.title}</h2>
						{#if me && v[me].delta !== null}
							{@const delta = v[me].delta ?? 0}
							<p class="rating">{tr('Wertung', 'Rating')} <span class="num">{(v[me].rating ?? 0) + delta}</span> <strong>({delta >= 0 ? '+' : '−'}{Math.abs(delta)})</strong></p>
						{/if}
						<div class="actions">
							{#if v.mode === 'casual' && me && !past && v.rematch}
								{#if v.rematch[me]}
									<span class="chip">{tr('Revanche angefragt …', 'Rematch asked …')}</span>
								{:else}
									<button class="btn small" data-tone="grass" onclick={() => send('rematch')}>
										{v.rematch[me === 'white' ? 'black' : 'white'] ? tr('Revanche annehmen', 'Accept rematch') : tr('Revanche', 'Rematch')}
									</button>
								{/if}
							{:else if v.mode === 'ranked' && me}
								<a class="btn small" data-tone="grass" href="/games/chess/#gewertet">{tr('Neue Partie suchen', 'Find a new game')}</a>
							{:else if v.tournament}
								<a class="btn small" data-tone="grass" href={tournamentHref(v.tournament)}>{tr('Zum Turnier', 'To the tournament')}</a>
							{/if}
							{#if v.status === 'finished' && v.position.ply > 0}
								<a class="btn small" data-tone="diamond" href={analysisHref(v.id)}>{tr('Partie analysieren', 'Review the game')}</a>
							{/if}
							<button class="btn small" onclick={() => (resultOpen = false)}>{tr('Brett ansehen', 'View the board')}</button>
						</div>
					</div>
				{/if}
			</div>
			<PlayerBar
				side={v[bottom]}
				color={bottom}
				clock={clockOf(bottom)}
				running={v.running === bottom}
				toMove={active && v.position.turn === bottom}
				you={me === bottom}
				taken={material(bottom).pieces}
				lead={material(bottom).lead}
				outcome={!active ? outcomeFor(v.result, bottom) : null}
			/>
		</div>

		<div class="side-col">
			{#if active && me && !past}
				<div class="controls">
					{#if v.drawOffer && v.drawOffer !== me}
						<div class="offer box flat" data-tone="gold">
							<p class="strong">{tr(`${opponentName} bietet Remis an`, `${opponentName} offers a draw`)}</p>
							<div class="actions">
								<button class="btn small" data-tone="grass" onclick={() => send('draw-answer', { accept: true })}>{tr('Annehmen', 'Accept')}</button>
								<button class="btn small" onclick={() => send('draw-answer', { accept: false })}>{tr('Ablehnen', 'Decline')}</button>
							</div>
						</div>
					{/if}
					{#if confirmResign}
						<div class="offer box flat" data-tone="redstone">
							<p class="strong">{tr('Wirklich aufgeben?', 'Really resign?')}</p>
							<div class="actions">
								<button class="btn small" data-tone="redstone" onclick={() => send('resign')}>{tr('Ja, aufgeben', 'Yes, resign')}</button>
								<button class="btn small" onclick={() => (confirmResign = false)}>{tr('Weiterspielen', 'Keep playing')}</button>
							</div>
						</div>
					{:else}
						<div class="buttons">
							{#if v.canAbort}
								<button class="btn small" onclick={() => send('abort')}>{tr('Abbrechen', 'Abort')}</button>
							{/if}
							<button class="btn small" disabled={!v.canOffer} onclick={() => send('draw-offer')}>
								{v.drawOffer === me ? tr('Remis angeboten', 'Draw offered') : tr('Remis anbieten', 'Offer a draw')}
							</button>
							<button class="btn small" onclick={() => (confirmResign = true)}>{tr('Aufgeben', 'Resign')}</button>
						</div>
					{/if}
					{#if v.canAbort}
						<p class="soft small">
							{tr('Abbrechen geht, bis beide gezogen haben: ohne Ergebnis', 'You can abort until both have moved: no result')}{v.rated ? tr(' und ohne Wertung', ' and no rating') : ''}.
						</p>
					{/if}
				</div>
			{:else if !active && result && !resultOpen}
				<button class="btn small" onclick={() => (resultOpen = true)}>{tr('Ergebnis zeigen', 'Show result')}</button>
			{/if}
			<MoveList san={v.position.san} shown={ply} onshow={(p) => (shown = p === v.position.ply ? null : p)} />
			<p class="soft small facts">
				{v.mode === 'ranked'
					? tr('Gewertet', 'Rated')
					: `${MODE_LABELS[v.mode]}${v.rated ? tr(', gewertet', ', rated') : tr(', ohne Wertung', ', unrated')}`}{v.timeControl
					? ` · ${timeLabel(`${v.timeControl.base.white / 60000}+${v.timeControl.inc / 1000}`)}`
					: tr(' · ohne Uhr', ' · no clock')}{v.armageddon
					? tr(' · Armageddon: Schwarz hat weniger Zeit, ein Remis gewinnt für Schwarz', ' · Armageddon: Black has less time, a draw wins for Black')
					: ''}
			</p>
			{#if v.tournament && (!active || me === null)}<a class="btn small" href={tournamentHref(v.tournament)}>{tr('Zum Turnier', 'To the tournament')}</a>{/if}
		</div>
	</div>
{/snippet}

<style>
	.play {
		display: flex;
		flex-direction: column;
		align-items: center;
		width: 100%;
	}

	.panel {
		display: grid;
		gap: 12px;
		width: min(100%, 620px);
	}

	.panel p {
		margin: 0;
	}

	.title {
		margin: 0;
		font-size: var(--pix-3);
		line-height: 28px;
		text-transform: uppercase;
	}

	.strong {
		margin: 0;
		font-weight: 800;
	}

	.small:not(.btn) {
		font-size: 0.85rem;
	}

	.note {
		width: min(100%, 520px);
	}

	.note p {
		margin: 0 0 8px;
	}

	.stake-note {
		margin: 0 0 12px;
		font-weight: 800;
	}

	.join {
		display: flex;
		flex-wrap: wrap;
		align-items: flex-end;
		gap: 8px 14px;
	}

	.join label,
	.settings label {
		display: grid;
		gap: 4px;
		font-size: 0.85rem;
		font-weight: 800;
	}

	.join .input {
		width: 220px;
		margin: 2px;
	}

	.join .btn,
	.actions .btn {
		margin-block: 0 8px;
	}

	.error {
		flex-basis: 100%;
		margin: 0;
		color: var(--redstone);
		font-weight: 700;
	}

	.invite {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 8px 16px;
	}

	.code {
		font-weight: 800;
		text-transform: uppercase;
	}

	.code .num {
		margin-left: 6px;
		padding: 6px 10px;
		background: var(--paper-2);
		box-shadow: var(--outline-thin);
		letter-spacing: 0;
	}

	.settings {
		display: flex;
		flex-wrap: wrap;
		gap: 12px 20px;
	}

	.settings select {
		margin: 2px;
	}

	fieldset {
		margin: 0;
		padding: 0;
		border: 0;
	}

	legend {
		margin-bottom: 4px;
		font-size: 0.85rem;
		font-weight: 800;
	}

	.choices {
		display: flex;
		gap: 6px;
	}

	.choice {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 8px 12px;
		background: var(--white);
		box-shadow: var(--outline-thin);
		margin: 2px;
		font-weight: 700;
		cursor: pointer;
	}

	.choice.on {
		background: var(--gold);
		color: var(--on-tone);
	}

	.choice:has(input:disabled) {
		cursor: default;
	}

	.choice:has(input:focus-visible) {
		outline: 3px solid var(--focus);
		outline-offset: 2px;
	}

	.seats {
		display: grid;
		gap: 8px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.seats li {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 8px;
		padding: 8px 0;
		border-top: 2px solid color-mix(in srgb, var(--ink) 12%, transparent);
		font-weight: 600;
	}

	.dot {
		width: 10px;
		height: 10px;
		background: var(--ink-soft);
		opacity: 0.4;
	}

	.dot.on {
		background: var(--grass);
		opacity: 1;
	}

	.chip.ready {
		background: var(--grass);
		color: var(--on-tone);
	}

	.link {
		padding: 0;
		border: 0;
		background: none;
		color: var(--redstone);
		font: inherit;
		font-weight: 800;
		text-decoration: underline 2px;
		cursor: pointer;
	}

	.actions {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0 6px;
	}

	.message {
		min-height: 24px;
		font-weight: 700;
	}

	/* ----- the game: board on the left, panel on the right (below on phones) ----- */
	.arena {
		display: grid;
		grid-template-areas: 'status' 'board' 'side';
		/* never as wide as its content: the board would hold its own column open */
		grid-template-columns: minmax(0, 1fr);
		gap: 10px;
		width: 100%;
		min-width: 0;
		max-width: 980px;
	}

	@media (min-width: 900px) {
		.arena {
			grid-template-areas: 'board status' 'board side';
			grid-template-columns: minmax(0, 1fr) 300px;
			grid-template-rows: auto 1fr;
			align-items: start;
			gap: 10px 24px;
		}
	}

	.status {
		grid-area: status;
		display: grid;
		gap: 2px;
		margin: 2px;
	}

	.status.mine {
		box-shadow:
			var(--outline-thin),
			inset 4px 0 0 var(--grass);
	}

	.warn {
		color: var(--redstone);
	}

	.board-col {
		grid-area: board;
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		justify-items: center;
		gap: 8px;
		width: min(100%, max(300px, calc(var(--room) - 40px)));
		justify-self: center;
	}

	.board-wrap {
		position: relative;
		width: 100%;
	}

	/* the player bars line up with the board */
	.board-col > :global(.bar) {
		width: calc(var(--board) + 2px);
		max-width: 100%;
		box-sizing: border-box;
	}

	.result {
		position: absolute;
		top: 50%;
		left: 50%;
		z-index: 20;
		display: grid;
		gap: 8px;
		width: min(88%, 360px);
		padding: 16px 18px 10px;
		background: var(--tone);
		color: var(--on-tone);
		box-shadow: var(--bevel), var(--outline), var(--drop);
		translate: -50% -50%;
		text-align: center;
	}

	.result p {
		margin: 0;
	}

	.result .eyebrow {
		opacity: 0.8;
	}

	.result .rating {
		font-weight: 700;
	}

	.result .actions {
		justify-content: center;
		margin-top: 4px;
	}

	.side-col {
		grid-area: side;
		display: grid;
		gap: 10px;
		align-content: start;
	}

	.controls {
		display: grid;
		gap: 8px;
	}

	.controls p {
		margin: 0;
	}

	.buttons {
		display: flex;
		flex-wrap: wrap;
		gap: 0 6px;
	}

	/* the buttons share the row, none is left alone in a second one */
	.buttons .btn {
		flex: 1 1 auto;
		margin-block: 0 8px;
	}

	.offer {
		display: grid;
		gap: 6px;
	}

	.offer p {
		margin: 0;
	}

	.facts {
		margin: 0;
	}

	/* not possible right now: clearly not clickable */
	.play .btn:disabled {
		cursor: default;
		filter: grayscale(1);
		opacity: 0.55;
		transform: none;
	}


	.loading .skeleton {
		display: block;
		width: min(560px, 90vw);
		height: min(560px, 90vw);
	}
</style>
