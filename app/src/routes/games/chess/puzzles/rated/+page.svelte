<script lang="ts">
	import { tr } from '$lib/i18n';
	import { account, api, errorText } from '$lib/account.svelte';
	import { getGame } from '$lib/games';
	import { isMuted, setMuted, sounds } from '$lib/games/chess/sounds';
	import PuzzleArena from '$lib/games/chess/PuzzleArena.svelte';
	import PuzzlePath from '$lib/games/chess/PuzzlePath.svelte';
	import { placeName, placeOf } from '$lib/games/chess/path';
	import { PuzzlePlay, themeNames, toMove, type MoveOutcome, type PuzzleView } from '$lib/games/chess/puzzle.svelte';
	import GameShell from '$lib/games/GameShell.svelte';
	import MediaToggle from '$lib/games/MediaToggle.svelte';
	import Stat from '$lib/games/Stat.svelte';
	import BandDeco from '$lib/minecraft/BandDeco.svelte';
	import { reveal } from '$lib/minecraft/reveal';

	/**
	 * Rated puzzles: one puzzle after another near the own puzzle rating. The first wrong move
	 * fails it; solving raises the rating, failing lowers it (Elo against the puzzle's rating, on
	 * the server). The rating is a place on the path from Holz to Netherit. Accounts only.
	 */
	interface Profile {
		rating: number;
		peak: number;
		solved: number;
		failed: number;
		streak: number;
		bestStreak: number;
		provisional: boolean;
		recent: { id: string; puzzleRating: number; won: boolean; delta: number; rating: number; at: number }[];
		open: boolean;
	}
	interface Attempt extends PuzzleView {
		attempt: number;
	}
	interface Rated extends MoveOutcome {
		delta?: number;
		rating?: number;
		solution?: { line: string[]; san: string[] };
	}

	const chess = getGame('chess')!;
	const game = { id: 'chess-rated', name: tr('Gewertete Puzzles', 'Rated puzzles'), tone: 'emerald', icon: chess.icon };
	const play = new PuzzlePlay();
	let profile = $state<Profile | null>(null);
	let current = $state<Attempt | null>(null);
	let outcome = $state<{ won: boolean; delta: number; rating: number; before: number } | null>(null);
	let message = $state<{ tone: 'grass' | 'redstone' | 'gold' | null; text: string } | null>(null);
	let problem = $state<string | null>(null);
	let board = $state<{ name: string; rating: number; peak: number; solved: number; failed: number }[] | null>(null);
	let muted = $state(false);
	let busy = $state(false);

	const rating = $derived(outcome?.rating ?? profile?.rating ?? 1000);
	const curve = $derived(profile ? [...profile.recent].reverse().map((r) => r.rating) : []);

	$effect(() => {
		muted = isMuted();
		api<{ players: typeof board }>('chess/puzzles/rated/leaderboard')
			.then((res) => (board = res.players))
			.catch(() => (board = []));
	});
	$effect(() => {
		void account.user;
		if (!account.ready || !account.user) return;
		loadProfile().then(() => {
			if (profile?.open) next();
		});
	});
	$effect(() => () => play.stop());

	async function loadProfile() {
		try {
			profile = await api<Profile>('chess/puzzles/rated');
		} catch (err) {
			problem = errorText(err);
		}
	}

	async function next() {
		busy = true;
		message = null;
		outcome = null;
		try {
			current = await api<Attempt>('chess/puzzles/rated/next', {});
			play.load(current);
		} catch (err) {
			message = { tone: 'redstone', text: errorText(err) };
		} finally {
			busy = false;
		}
	}

	async function onmove(uci: string) {
		if (!current) return;
		const before = profile?.rating ?? 1000;
		let last: Rated | null = null;
		try {
			const res = await play.play(
				uci,
				async (u) => {
					last = await api<Rated>('chess/puzzles/rated/move', { uci: u });
					return last;
				},
				false
			);
			const rated = last as Rated | null;
			if (res.status === 'right') {
				message = { tone: 'gold', text: tr('Richtig! Weiter.', 'Right! Keep going.') };
				return;
			}
			outcome = { won: res.status === 'solved', delta: rated?.delta ?? 0, rating: rated?.rating ?? before, before };
			if (outcome.won) {
				sounds.win();
				message = { tone: 'grass', text: tr('Gelöst!', 'Solved!') };
			} else {
				sounds.loss();
				message = { tone: 'redstone', text: tr('Leider falsch. Hier ist die Lösung.', 'Wrong, sadly. Here is the solution.') };
				if (rated?.solution && current) {
					const start = current;
					setTimeout(() => play.showLine(start, rated.solution!.line, rated.solution!.san, 650), 900);
				}
			}
			await loadProfile();
		} catch (err) {
			message = { tone: 'redstone', text: errorText(err) };
		}
	}

	function toggleSound() {
		muted = !muted;
		setMuted(muted);
	}

	const signed = (n: number) => (n >= 0 ? `+${n}` : `−${Math.abs(n)}`);

	// a small curve of the last 30 ratings
	const spark = $derived.by(() => {
		if (curve.length < 2) return null;
		const min = Math.min(...curve);
		const max = Math.max(...curve);
		const span = Math.max(1, max - min);
		return curve.map((r, i) => `${(i / (curve.length - 1)) * 100},${30 - ((r - min) / span) * 28 - 1}`).join(' ');
	});
</script>

<svelte:head>
	<title>{tr('Gewertete Schach-Puzzles', 'Rated chess puzzles')} · Games · mrxmrq</title>
	<meta name="description" content={tr('Schach-Puzzles mit eigener Wertung: steig auf dem Pfad von Holz bis Netherit.', 'Chess puzzles with their own rating: climb the path from Wood to Netherite.')} />
</svelte:head>

<GameShell {game} eyebrow={tr('Schach-Puzzles', 'Chess puzzles')} jumps={false} start={!account.user} fullscreen={!!current}>
	{#snippet status()}
		<Stat label={tr('Puzzle-Wertung', 'Puzzle rating')} value={account.user ? rating : '–'} tone="emerald" />
		<Stat label={tr('Stufe', 'Level')} value={account.user ? placeName(placeOf(rating)) : '–'} />
		<Stat label={tr('Serie', 'Streak')} value={profile?.streak ?? 0} />
		<MediaToggle kind="sound" on={!muted} onclick={toggleSound} />
	{/snippet}

	<div class="play">
		{#if !account.ready}
			<div class="loading" aria-busy="true"><span class="skeleton"></span></div>
		{:else if !account.user}
			<div class="box flat note">
				<p class="strong">{tr('Gewertete Puzzles gibt es mit Konto.', 'Rated puzzles need an account.')}</p>
				<p class="soft">{tr('Deine Wertung und dein Platz auf dem Pfad gehören dann dir, auf jedem Gerät.', 'Your rating and your place on the path then belong to you, on every device.')}</p>
				<div class="buttons">
					<a class="btn small" data-tone="emerald" href="/account/">{tr('Anmelden', 'Sign in')}</a>
					<a class="btn small" href="/games/chess/puzzles/daily/">{tr('Puzzle des Tages (ohne Konto)', 'Puzzle of the day (no account)')}</a>
				</div>
			</div>
		{:else if problem}
			<div class="box flat note" role="alert"><p class="strong">{problem}</p></div>
		{:else if !current}
			<div class="intro box">
				{#if profile}<PuzzlePath rating={profile.rating} peak={profile.peak} compact />{/if}
				<p class="soft">{tr('Ein Puzzle nach dem anderen, passend zu deiner Wertung. Der erste falsche Zug zählt als nicht gelöst.', 'One puzzle after another, matched to your rating. The first wrong move counts as not solved.')}</p>
				<button class="btn" data-tone="emerald" disabled={busy} onclick={next}>{profile?.solved || profile?.failed ? tr('Weiter', 'Continue') : tr('Los geht’s', 'Let’s go')}</button>
				{#if message}<p class="error" role="alert">{message.text}</p>{/if}
			</div>
		{:else}
			<PuzzleArena {play} startFen={current.fen} {onmove}>
				{#snippet info()}
					<p class="eyebrow">{tr('Gewertetes Puzzle', 'Rated puzzle')} · {tr('Wertung', 'rating')} {current?.rating}</p>
					<h2 class="title">{toMove(current!.color)}</h2>
					{#if outcome}<p class="soft small">{themeNames(current?.themes).join(' · ')}</p>{/if}
				{/snippet}
				{#snippet side()}
					<div class="feedback box flat" data-tone={message?.tone ?? undefined} role="status" aria-live="polite">
						{#if message}
							<p class="strong">{message.text}</p>
						{:else}
							<p class="soft">{tr('Finde den besten Zug. Ein falscher Zug beendet das Puzzle.', 'Find the best move. A wrong move ends the puzzle.')}</p>
						{/if}
						{#if outcome}
							<p class="delta" class:up={outcome.delta >= 0}>{outcome.before} → {outcome.rating} ({signed(outcome.delta)})</p>
						{/if}
					</div>
					{#if outcome}
						<button class="btn next" data-tone="grass" disabled={busy || play.busy} onclick={next}>{tr('Nächstes Puzzle', 'Next puzzle')}</button>
					{/if}
				{/snippet}
			</PuzzleArena>
		{/if}
	</div>
</GameShell>

{#if account.user && profile}
	<section id="pfad" class="band teeth" data-tone="emerald" aria-labelledby="path-h">
		<BandDeco seed={47} count={5} />
		<div class="wrap">
			<div class="band-head" use:reveal>
				<div>
					<h2 id="path-h" class="h-band">{tr('Dein Pfad', 'Your path')}</h2>
					<p class="soft">{tr('Von Holz über Stein, Eisen, Gold und Diamant bis Netherit: jede Stufe sind 100 Punkte.', 'From Wood through Stone, Iron, Gold and Diamond to Netherite: every level is 100 points.')}</p>
				</div>
			</div>
			<div class="grid2" use:reveal={false}>
				<div class="box"><PuzzlePath rating={profile.rating} peak={profile.peak} /></div>
				<div class="box facts">
					<dl>
						<div><dt>{tr('Wertung', 'Rating')}</dt><dd class="num">{profile.rating}{profile.provisional ? '?' : ''}</dd></div>
						<div><dt>{tr('Bestwert', 'Best')}</dt><dd class="num">{profile.peak}</dd></div>
						<div><dt>{tr('Gelöst', 'Solved')}</dt><dd class="num">{profile.solved}</dd></div>
						<div><dt>{tr('Nicht gelöst', 'Failed')}</dt><dd class="num">{profile.failed}</dd></div>
						<div><dt>{tr('Beste Serie', 'Best streak')}</dt><dd class="num">{profile.bestStreak}</dd></div>
					</dl>
					{#if spark}
						<svg class="spark" viewBox="0 0 100 30" preserveAspectRatio="none" role="img" aria-label={tr('Verlauf deiner Wertung', 'Your rating over time')}>
							<polyline points={spark} />
						</svg>
					{/if}
					{#if profile.provisional}<p class="soft small">{tr('Das ? heißt: vorläufig, bis 30 Puzzles gespielt sind.', 'The ? means provisional, until 30 puzzles are played.')}</p>{/if}
					{#if profile.recent.length}
						<ol class="recent" aria-label={tr('Letzte Puzzles', 'Last puzzles')}>
							{#each profile.recent.slice(0, 12) as r, i (i)}
								<li class:won={r.won}>{r.won ? '✓' : '✗'} <span class="num">{r.puzzleRating}</span> <strong>{signed(r.delta)}</strong></li>
							{/each}
						</ol>
					{/if}
				</div>
			</div>
		</div>
	</section>
{/if}

<section id="bestenlisten" class="band teeth" aria-labelledby="boards-h">
	<div class="wrap">
		<div class="band-head" use:reveal>
			<div>
				<h2 id="boards-h" class="h-band">{tr('Rangliste', 'Ranking')}</h2>
				<p class="soft">{tr('Puzzle-Wertung, ab 10 gespielten Puzzles', 'Puzzle rating, from 10 puzzles played')}</p>
			</div>
		</div>
		<div class="box ranking" use:reveal={false}>
			{#if !board}
				<span class="skeleton line"></span>
			{:else if !board.length}
				<p class="soft">{tr('Noch niemand hat 10 gewertete Puzzles gespielt.', 'Nobody has played 10 rated puzzles yet.')}</p>
			{:else}
				<table>
					<thead><tr><th scope="col">#</th><th scope="col">{tr('Name', 'Name')}</th><th scope="col">{tr('Wertung', 'Rating')}</th><th scope="col">{tr('Stufe', 'Level')}</th><th scope="col" class="wide-only">{tr('Gelöst', 'Solved')}</th></tr></thead>
					<tbody>
						{#each board as row, i (row.name)}
							<tr class:me={row.name === account.user?.name}>
								<td class="num">{i + 1}</td>
								<td>{row.name}</td>
								<td class="num">{row.rating}</td>
								<td>{placeName(placeOf(row.rating))}</td>
								<td class="num wide-only">{row.solved}</td>
							</tr>
						{/each}
					</tbody>
				</table>
			{/if}
		</div>
	</div>
</section>

<style>
	.play {
		display: flex;
		flex-direction: column;
		align-items: center;
		width: 100%;
	}

	.note,
	.intro {
		display: grid;
		gap: 12px;
		width: min(100%, 560px);
	}

	.note p,
	.intro p {
		margin: 0;
	}

	.intro > .btn {
		justify-self: start;
	}

	.loading .skeleton {
		display: block;
		width: min(90vw, 480px);
		aspect-ratio: 1;
	}

	.title {
		font-family: var(--font-display);
		font-size: var(--pix-3);
		line-height: 1.2;
		text-transform: uppercase;
	}

	.strong {
		font-weight: 800;
	}

	.small {
		font-size: 0.85rem;
	}

	.error {
		color: var(--redstone);
		font-weight: 700;
	}

	.feedback {
		display: grid;
		gap: 6px;
		margin: 2px;
	}

	.feedback[data-tone] {
		background: var(--tone);
		color: var(--on-tone);
	}

	.feedback p {
		margin: 0;
	}

	.delta {
		font-family: var(--font-display);
		font-size: 1.1rem;
	}

	.buttons {
		display: flex;
		flex-wrap: wrap;
		gap: 0 6px;
	}

	.buttons .btn,
	.next {
		margin-block: 0 8px;
	}

	.play .btn:disabled {
		cursor: default;
		filter: grayscale(1);
		opacity: 0.55;
		transform: none;
	}

	.grid2 {
		display: grid;
		gap: 16px;
	}

	@media (min-width: 900px) {
		.grid2 {
			grid-template-columns: 1.4fr 1fr;
			align-items: start;
		}
	}

	.facts {
		display: grid;
		gap: 12px;
	}

	.facts p {
		margin: 0;
	}

	dl {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(110px, 1fr));
		gap: 10px;
		margin: 0;
	}

	dt {
		font-size: 0.75rem;
		font-weight: 800;
		text-transform: uppercase;
		opacity: 0.75;
	}

	dd {
		margin: 0;
		font-family: var(--font-display);
		font-size: 1.3rem;
	}

	.spark {
		width: 100%;
		height: 60px;
		background: var(--paper-2);
		box-shadow: var(--outline-thin);
	}

	.spark polyline {
		fill: none;
		stroke: var(--emerald);
		stroke-width: 2;
		vector-effect: non-scaling-stroke;
	}

	.recent {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
		margin: 0;
		padding: 0;
		list-style: none;
		font-size: 0.85rem;
	}

	.recent li {
		padding: 3px 7px;
		background: color-mix(in srgb, var(--redstone) 25%, transparent);
		box-shadow: var(--outline-thin);
	}

	.recent li.won {
		background: color-mix(in srgb, var(--grass) 30%, transparent);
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

	.ranking tr.me td {
		background: color-mix(in srgb, var(--emerald) 22%, transparent);
	}

	.line {
		display: block;
		height: 44px;
	}

	@media (max-width: 560px) {
		.wide-only {
			display: none;
		}
	}
</style>
