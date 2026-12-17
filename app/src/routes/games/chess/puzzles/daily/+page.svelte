<script lang="ts">
	import { tr } from '$lib/i18n';
	import { errorText } from '$lib/account.svelte';
	import { getGame } from '$lib/games';
	import { isMuted, setMuted, sounds } from '$lib/games/chess/sounds';
	import PuzzleArena from '$lib/games/chess/PuzzleArena.svelte';
	import { PuzzlePlay, themeNames, toMove, type MoveOutcome, type PuzzleView } from '$lib/games/chess/puzzle.svelte';
	import { fmtCountdown, fmtDay, fmtTime } from '$lib/games/format';
	import GameShell from '$lib/games/GameShell.svelte';
	import Leaderboard from '$lib/games/Leaderboard.svelte';
	import MediaToggle from '$lib/games/MediaToggle.svelte';
	import PlayerStats from '$lib/games/PlayerStats.svelte';
	import { GameRun, Ticker } from '$lib/games/run.svelte';
	import Stat from '$lib/games/Stat.svelte';
	import BandDeco from '$lib/minecraft/BandDeco.svelte';
	import { reveal } from '$lib/minecraft/reveal';

	/**
	 * The chess puzzle of the day: the same for everyone, harder over the week. The clock starts
	 * with the start button; a wrong move is a mistake and can be tried again, the hint names the
	 * piece. Solved puzzles keep the streak going (accounts) and count on the boards.
	 */
	interface DailyPuzzle extends PuzzleView {
		format: 'chess';
		number: number;
		solution: { line: string[]; san: string[] } | null;
	}
	type DailyView = Awaited<ReturnType<GameRun<DailyPuzzle>['act']>> & { result?: MoveOutcome; hint?: string };

	const chess = getGame('chess')!;
	const game = { id: 'chess-daily', name: tr('Puzzle des Tages', 'Puzzle of the day'), tone: 'emerald', icon: chess.icon };
	const run = new GameRun<DailyPuzzle>('chess-daily', 'daily');
	const play = new PuzzlePlay();
	const ticker = new Ticker();
	let problem = $state<string | null>(null);
	let message = $state<{ tone: 'grass' | 'redstone' | 'gold' | null; text: string } | null>(null);
	let hint = $state<string | null>(null);
	let refresh = $state(0);
	let muted = $state(false);

	const view = $derived(run.view);
	const puzzle = $derived(view?.puzzle ?? null);
	const finished = $derived(!!view && view.run.status !== 'playing');
	const elapsed = $derived(view ? (finished ? (view.run.durationMs ?? view.run.elapsedMs) : view.run.elapsedMs + Math.max(0, ticker.now - run.receivedAt)) : 0);

	$effect(() => {
		muted = isMuted();
		run
			.peek()
			.then((v) => v && show(v))
			.catch((err) => (problem = errorText(err)));
	});
	$effect(() => {
		if (!view || finished) return;
		return ticker.start();
	});
	$effect(() => () => play.stop());

	function show(v: DailyView, animate = true) {
		if (v.run.status === 'playing') {
			play.load(v.puzzle, animate);
		} else if (v.puzzle.solution) {
			play.showLine(v.puzzle, v.puzzle.solution.line, v.puzzle.solution.san, 500);
			message = v.run.status === 'won' ? { tone: 'grass', text: tr('Heute schon gelöst!', 'Solved today already!') } : { tone: null, text: tr('So ging die Lösung.', 'This was the solution.') };
		}
	}

	async function start() {
		try {
			show((await run.start()) as DailyView);
		} catch (err) {
			problem = errorText(err);
		}
	}

	async function onmove(uci: string) {
		hint = null;
		try {
			const outcome = await play.play(
				uci,
				async (u) => {
					const v = (await run.act<DailyView>('chess', { uci: u })) as DailyView;
					return v.result!;
				},
				true
			);
			if (outcome.status === 'wrong') message = { tone: 'redstone', text: tr('Nicht ganz. Versuch es noch einmal!', 'Not quite. Try again!') };
			else if (outcome.status === 'right') message = { tone: 'gold', text: tr('Richtig! Weiter.', 'Right! Keep going.') };
			else {
				sounds.win();
				message = { tone: 'grass', text: tr('Gelöst!', 'Solved!') };
				refresh++;
			}
		} catch (err) {
			message = { tone: 'redstone', text: errorText(err) };
		}
	}

	async function askHint() {
		try {
			const v = (await run.act<DailyView>('chess', { hint: true })) as DailyView;
			if (v.hint) hint = play.hintText(v.hint);
		} catch (err) {
			message = { tone: 'redstone', text: errorText(err) };
		}
	}

	async function giveUp() {
		try {
			const v = (await run.act<DailyView>('give-up')) as DailyView;
			show(v);
			refresh++;
		} catch (err) {
			message = { tone: 'redstone', text: errorText(err) };
		}
	}

	function toggleSound() {
		muted = !muted;
		setMuted(muted);
	}
</script>

<svelte:head>
	<title>{tr('Schach-Puzzle des Tages', 'Chess puzzle of the day')} · Games · mrxmrq</title>
	<meta name="description" content={tr('Jeden Tag ein Schach-Puzzle für alle, mit Serie und Bestenliste. Montags leicht, sonntags schwer.', 'A chess puzzle for everyone every day, with streaks and leaderboards. Easy on Mondays, hard on Sundays.')} />
</svelte:head>

<GameShell {game} eyebrow={tr('Schach-Puzzles', 'Chess puzzles')} fullscreen={!!view}>
	{#snippet status()}
		<Stat label={tr('Zeit', 'Time')} value={view ? fmtTime(elapsed, false) : '–'} tone="emerald" live />
		<Stat label={tr('Fehler', 'Mistakes')} value={view?.run.mistakes ?? 0} />
		<Stat label={tr('Tipps', 'Hints')} value={view?.run.hints ?? 0} />
		{#if view?.streak}<Stat label={tr('Serie', 'Streak')} value={view.streak.current} tone="gold" />{/if}
		<MediaToggle kind="sound" on={!muted} onclick={toggleSound} />
	{/snippet}

	<div class="play">
		{#if problem}
			<div class="box flat note" role="alert"><p class="strong">{problem}</p></div>
		{:else if run.waiting}
			<div class="gate box">
				<p class="eyebrow">{fmtDay(run.today, true)}</p>
				<p class="big">{tr('Bereit?', 'Ready?')}</p>
				<p class="soft">{tr('Ein Puzzle, für alle dasselbe. Es wird über die Woche schwerer: montags leicht, sonntags schwer.', 'One puzzle, the same for everyone. It gets harder over the week: easy on Mondays, hard on Sundays.')}</p>
				<button class="btn" data-tone="emerald" disabled={run.busy} onclick={start}>Start</button>
				<p class="soft small">{tr('Die Zeit läuft erst, wenn du startest.', 'The clock only runs once you start.')}</p>
			</div>
		{:else if !view || !puzzle}
			<div class="loading" aria-busy="true"><span class="skeleton"></span></div>
		{:else}
			<PuzzleArena {play} startFen={puzzle.fen ?? puzzle.position.fen} {onmove}>
				{#snippet info()}
					<p class="eyebrow">{tr(`Puzzle Nr. ${puzzle.number}`, `Puzzle #${puzzle.number}`)} · {fmtDay(view.run.day)}</p>
					<h2 class="title">{toMove(puzzle.color)}</h2>
					<p class="soft small">
						{tr('Wertung', 'Rating')} {puzzle.rating}{#each themeNames(puzzle.themes) as theme (theme)} · {theme}{/each}
					</p>
				{/snippet}
				{#snippet side()}
					<div class="feedback box flat" data-tone={message?.tone ?? undefined} role="status" aria-live="polite">
						{#if message}
							<p class="strong">{message.text}</p>
						{:else}
							<p class="soft">{tr('Finde den besten Zug. Falsche Züge zählen als Fehler, du kannst es weiter versuchen.', 'Find the best move. Wrong moves count as mistakes, you can keep trying.')}</p>
						{/if}
						{#if hint}<p class="hint">{tr('Tipp:', 'Hint:')} {hint}</p>{/if}
					</div>
					{#if !finished}
						<div class="buttons">
							<button class="btn small" disabled={play.busy || !!hint} onclick={askHint}>{tr('Tipp', 'Hint')}</button>
							<button class="btn small" disabled={play.busy} onclick={giveUp}>{tr('Aufgeben', 'Give up')}</button>
						</div>
					{:else}
						<div class="box flat result">
							<p class="strong">
								{view.run.status === 'won' ? tr(`Gelöst in ${fmtTime(view.run.durationMs, false)}`, `Solved in ${fmtTime(view.run.durationMs, false)}`) : tr('Nicht gelöst', 'Not solved')}
							</p>
							<p class="soft small">{tr('Das nächste Puzzle kommt in', 'The next puzzle comes in')} {fmtCountdown(view.nextAt - view.serverNow)}.</p>
							<div class="buttons">
								<a class="btn small" data-tone="grass" href="/games/chess/puzzles/rated/">{tr('Gewertete Puzzles', 'Rated puzzles')}</a>
								<a class="btn small" href="/games/chess/puzzles/rush/">Puzzle Rush</a>
							</div>
						</div>
					{/if}
				{/snippet}
			</PuzzleArena>
		{/if}
	</div>
</GameShell>

<section id="bestenlisten" class="band teeth" aria-labelledby="boards-h">
	<div class="wrap">
		<div class="band-head" use:reveal>
			<div>
				<h2 id="boards-h" class="h-band">{tr('Bestenlisten', 'Leaderboards')}</h2>
				<p class="soft">{tr('Heute am schnellsten und ohne Fehler, Serien und Allzeit-Bestwerte', 'Fastest today and without mistakes, streaks and all-time bests')}</p>
			</div>
		</div>
		<Leaderboard game="chess-daily" tone="emerald" {refresh} run={view?.run.guest ? view.run.id : null} />
	</div>
</section>

<section id="statistik" class="band teeth" data-tone="emerald" aria-labelledby="stats-h">
	<BandDeco seed={23} count={5} />
	<div class="wrap">
		<div class="band-head" use:reveal>
			<div>
				<h2 id="stats-h" class="h-band">{tr('Deine Statistik', 'Your statistics')}</h2>
				<p class="soft">{tr('Serie, gelöste Tage und deine Zeiten', 'Streak, days solved and your times')}</p>
			</div>
		</div>
		<PlayerStats game="chess-daily" tone="emerald" {refresh} guestNote={tr('Mit einem Konto bekommst du eine Serie und erscheinst auf den Bestenlisten.', 'With an account you get a streak and appear on the leaderboards.')} />
	</div>
</section>

<style>
	.play {
		display: flex;
		flex-direction: column;
		align-items: center;
		width: 100%;
	}

	.gate {
		display: grid;
		gap: 10px;
		justify-items: center;
		width: min(100%, 460px);
		padding: 28px 20px 16px;
		text-align: center;
	}

	.gate p {
		margin: 0;
	}

	.big {
		font-family: var(--font-display);
		font-size: var(--pix-4, 32px);
		text-transform: uppercase;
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

	.feedback,
	.result {
		display: grid;
		gap: 6px;
		margin: 2px;
	}

	.feedback[data-tone] {
		background: var(--tone);
		color: var(--on-tone);
	}

	.feedback p,
	.result p {
		margin: 0;
	}

	.hint {
		font-weight: 700;
	}

	.buttons {
		display: flex;
		flex-wrap: wrap;
		gap: 0 6px;
	}

	.buttons .btn {
		flex: 1 1 auto;
		margin-block: 0 8px;
	}

	.play .btn:disabled {
		cursor: default;
		filter: grayscale(1);
		opacity: 0.55;
		transform: none;
	}
</style>
