<script lang="ts">
	import { tr } from '$lib/i18n';
	import { account, api } from '$lib/account.svelte';
	import { getGame } from '$lib/games';
	import PuzzlePath from '$lib/games/chess/PuzzlePath.svelte';
	import { fmtCountdown } from '$lib/games/format';
	import McHero from '$lib/minecraft/McHero.svelte';
	import { reveal } from '$lib/minecraft/reveal';

	/**
	 * The puzzle hub: the puzzle of the day, rated puzzles on the path, Puzzle Rush and the
	 * classics, with what the visitor has done in each.
	 */
	const chess = getGame('chess')!;

	let rated = $state<{ rating: number; peak: number; solved: number; failed: number } | null>(null);
	let rush = $state<Record<string, { best: number | null }> | null>(null);
	let today = $state<{ status: string | null; streak: number; nextAt: number; serverNow: number } | null>(null);
	let pool = $state<number | null>(null);

	$effect(() => {
		api<{ pool: number }>('chess/puzzles')
			.then((res) => (pool = res.pool))
			.catch(() => {});
	});
	$effect(() => {
		void account.user;
		if (!account.ready) return;
		api<{ run: { status: string } | null; streak?: { current: number }; nextAt: number; serverNow: number }>('games/chess-daily/start', { mode: 'daily', peek: true })
			.then((res) => (today = { status: res.run?.status ?? null, streak: res.streak?.current ?? 0, nextAt: res.nextAt, serverNow: res.serverNow }))
			.catch(() => {});
		if (!account.user) return;
		api<typeof rated>('chess/puzzles/rated')
			.then((res) => (rated = res))
			.catch(() => {});
		api<{ rush: Record<string, { best: number | null }> }>('games/chess-rush/stats')
			.then((res) => (rush = res.rush))
			.catch(() => {});
	});
</script>

<svelte:head>
	<title>{tr('Schach-Puzzles', 'Chess puzzles')} · Games · mrxmrq</title>
	<meta
		name="description"
		content={tr(
			'Schach-Puzzles: Puzzle des Tages, gewertete Puzzles mit Pfad von Holz bis Netherit, Puzzle Rush und klassische Mattbilder.',
			'Chess puzzles: puzzle of the day, rated puzzles with a path from Wood to Netherite, Puzzle Rush and classic mates.'
		)} />
</svelte:head>

<McHero
	tone={chess.tone}
	eyebrow={tr('Schach', 'Chess')}
	title={tr('Puzzles', 'Puzzles')}
	lead={tr(
		`Finde den besten Zug. ${pool ? `${pool.toLocaleString('de-DE')} Puzzles` : 'Tausende Puzzles'} von leicht bis meisterhaft, aus der freien Puzzle-Sammlung von Lichess.`,
		`Find the best move. ${pool ? `${pool.toLocaleString('en-US')} puzzles` : 'Thousands of puzzles'} from easy to masterful, from the free Lichess puzzle collection.`
	)}
/>

<section class="band teeth" aria-label={tr('Puzzle-Modi', 'Puzzle modes')}>
	<div class="wrap modes">
		<a class="mode box" href="/games/chess/puzzles/daily/" data-tone="emerald" use:reveal>
			<p class="eyebrow">{tr('Jeden Tag neu', 'New every day')}</p>
			<h2 class="h3">{tr('Puzzle des Tages', 'Puzzle of the day')}</h2>
			<p class="soft">{tr('Ein Puzzle für alle, montags leicht, sonntags schwer. Mit Serie und Bestenliste, auch ohne Konto.', 'One puzzle for everyone, easy on Mondays, hard on Sundays. With streaks and leaderboards, also without an account.')}</p>
			<p class="state">
				{#if today?.status === 'won'}✓ {tr('Heute gelöst', 'Solved today')} · {tr('neues in', 'next in')} {fmtCountdown(today.nextAt - today.serverNow)}
				{:else if today?.status === 'playing'}{tr('Angefangen – weiterspielen', 'Started – continue')}
				{:else if today?.status}{tr('Heute vorbei', 'Over for today')}
				{:else}{tr('Noch offen', 'Still open')}{/if}
				{#if today?.streak}· {tr('Serie', 'streak')} {today.streak}{/if}
			</p>
		</a>

		<a class="mode box wide" href="/games/chess/puzzles/rated/" data-tone="emerald" use:reveal>
			<p class="eyebrow">{tr('Mit Wertung', 'Rated')}</p>
			<h2 class="h3">{tr('Puzzle-Pfad', 'Puzzle path')}</h2>
			<p class="soft">{tr('Puzzles passend zu deiner Stärke. Jede Lösung bringt Punkte, jeder Fehler kostet welche. Steig auf von Holz bis Netherit.', 'Puzzles matched to your strength. Every solve earns points, every miss costs some. Climb from Wood to Netherite.')}</p>
			{#if rated}
				<PuzzlePath rating={rated.rating} peak={rated.peak} compact />
			{:else if account.ready && !account.user}
				<p class="state">{tr('Mit Konto', 'With an account')}</p>
			{/if}
		</a>

		<a class="mode box" href="/games/chess/puzzles/rush/" data-tone="redstone" use:reveal>
			<p class="eyebrow">{tr('Auf Zeit', 'Against the clock')}</p>
			<h2 class="h3">Puzzle Rush</h2>
			<p class="soft">{tr('So viele Puzzles wie möglich, immer schwerer: 3 Minuten, 5 Minuten oder Survival. Drei Fehler und es ist vorbei.', 'As many puzzles as you can, ever harder: 3 minutes, 5 minutes or survival. Three misses and it’s over.')}</p>
			<p class="state">
				{#if rush}
					{tr('Rekorde', 'Records')}: 3 Min <strong class="num">{rush['3']?.best ?? '–'}</strong> · 5 Min <strong class="num">{rush['5']?.best ?? '–'}</strong> · Survival <strong class="num">{rush.survival?.best ?? '–'}</strong>
				{:else if account.ready && !account.user}{tr('Mit Konto', 'With an account')}{/if}
			</p>
		</a>

		<a class="mode box" href="/games/chess/puzzles/classics/" use:reveal>
			<p class="eyebrow">{tr('Zum Üben', 'For practice')}</p>
			<h2 class="h3">{tr('Klassiker', 'Classics')}</h2>
			<p class="soft">{tr('Berühmte Mattbilder und Stellungen aus großen Partien, von der Opernpartie bis zur Unsterblichen. Ohne Wertung, so oft du willst.', 'Famous mating patterns and positions from great games, from the Opera Game to the Immortal Game. Unrated, as often as you like.')}</p>
		</a>
	</div>
</section>

<section class="band" aria-label={tr('Herkunft', 'Source')}>
	<div class="wrap">
		<p class="soft small credit">
			{tr('Die Puzzles des Tages, der Wertung und von Rush stammen aus der', 'The puzzles of the day, the rated ones and Rush come from the')}
			<a href="https://database.lichess.org/#puzzles" rel="noopener">{tr('Puzzle-Datenbank von Lichess', 'Lichess puzzle database')}</a>
			{tr('(CC0). Ihre Wertung bekommen sie dort aus vielen tausend Lösungsversuchen.', '(CC0). They get their rating there from many thousands of attempts.')}
		</p>
	</div>
</section>

<style>
	.modes {
		display: grid;
		gap: 16px;
	}

	@media (min-width: 860px) {
		.modes {
			grid-template-columns: 1fr 1fr;
		}

		.wide {
			grid-row: span 2;
		}
	}

	.mode {
		display: grid;
		align-content: start;
		gap: 8px;
		color: inherit;
		text-decoration: none;
		transition: transform 0.1s;
	}

	.mode:hover,
	.mode:focus-visible {
		transform: translateY(-2px);
	}

	.mode[data-tone] {
		box-shadow:
			var(--outline),
			inset 0 6px 0 var(--tone);
	}

	.mode p {
		margin: 0;
	}

	.h3 {
		margin: 0;
		font-family: var(--font-display);
		font-size: var(--pix-3);
		line-height: 28px;
		text-transform: uppercase;
	}

	.state {
		font-weight: 800;
	}

	.small {
		font-size: 0.85rem;
	}

	.credit a {
		text-decoration: underline 2px;
	}

	@media (prefers-reduced-motion: reduce) {
		.mode {
			transition: none;
		}
	}
</style>
