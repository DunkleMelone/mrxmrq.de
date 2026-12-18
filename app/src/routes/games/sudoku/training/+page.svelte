<script lang="ts">
	import { onMount } from 'svelte';
	import { tr } from '$lib/i18n';
	import { useFooter } from '$lib/footer.svelte';
	import { getGame } from '$lib/games';
	import { DIFFICULTY_NAMES, fmtTime } from '$lib/games/format';
	import GameShell from '$lib/games/GameShell.svelte';
	import Stat from '$lib/games/Stat.svelte';
	import Board from '$lib/games/sudoku/Board.svelte';
	import { conflicts, countOf, History, move, place, toggleNote, type Grid } from '$lib/games/sudoku/logic';
	import Pad from '$lib/games/sudoku/Pad.svelte';
	import {
		candidates,
		explain,
		generate,
		hint as findHint,
		LEVELS,
		nudge,
		techniqueName,
		toCells,
		type Hint,
		type Level,
		type TrainingPuzzle
	} from '$lib/games/sudoku/trainer';
	import BandDeco from '$lib/minecraft/BandDeco.svelte';
	import { reveal } from '$lib/minecraft/reveal';

	/**
	 * Sudoku training: puzzles made in the browser, hints that explain the next logical step. Nothing
	 * goes to the server, so it counts for no leaderboard, streak or coins. Progress stays in this
	 * browser (local storage) so a reload continues.
	 */

	const game = getGame('sudoku')!;
	const KEY = 'sudoku-training';
	const NOTHING = new Set<number>();
	const empty = (): Grid => ({ entries: '0'.repeat(81), notes: Array(81).fill(0) });

	let level = $state<Level>('medium');
	let puzzle = $state<TrainingPuzzle | null>(null);
	let grid = $state<Grid>(empty());
	let history = new History();
	let steps = $state(0);
	let selected = $state<number | null>(null);
	let notesMode = $state(false);
	let showWrong = $state(false);
	let hintsUsed = $state(0);
	let elapsed = $state(0);
	let generating = $state(false);

	/** the open hint: depth 1 only says where to look, depth 2 explains step by step */
	let open = $state<{ hint: Hint; depth: 1 | 2; index: number } | null>(null);

	const solved = $derived(!!puzzle && grid.entries === puzzle.solution);
	const clashes = $derived(conflicts(grid.entries));
	const counts = $derived(Array.from({ length: 9 }, (_, k) => countOf(grid.entries, k + 1)));
	const canUndo = $derived(steps >= 0 && history.canUndo);
	const canRedo = $derived(steps >= 0 && history.canRedo);
	const wrong = $derived(
		showWrong && puzzle ? new Set([...grid.entries].flatMap((e, i) => (e !== '0' && e !== puzzle!.solution[i] ? [i] : []))) : NOTHING
	);

	const step = $derived(open ? open.hint.steps[open.depth === 1 ? 0 : open.index] : null);
	const lastStep = $derived(open ? open.hint.steps[open.hint.steps.length - 1] : null);
	const area = $derived(step && step.technique !== 'mistake' ? new Set(step.units.flatMap((u) => u.cells)) : NOTHING);
	const marked = $derived(open?.depth === 2 && step && !step.place ? new Set(step.cells) : NOTHING);
	const struck = $derived(open?.depth === 2 && step?.removed.length ? new Map(step.removed.map((r) => [r.cell, r.mask])) : null);
	const target = $derived(open?.depth === 2 && step?.place ? step.place.cell : null);

	useFooter(() => ({
		links: [
			{ href: '#game-title', label: tr('Training', 'Training') },
			{ href: '#techniken', label: tr('Techniken', 'Techniques') }
		]
	}));

	// ---------- starting and keeping ----------

	function newPuzzle(next: Level = level) {
		generating = true;
		level = next;
		// let the button show that it is busy before the (short) work blocks the page
		setTimeout(() => {
			puzzle = generate(next);
			grid = { entries: puzzle.givens, notes: Array(81).fill(0) };
			history = new History();
			steps = 0;
			hintsUsed = 0;
			elapsed = 0;
			open = null;
			selected = puzzle.givens.indexOf('0');
			generating = false;
		}, 20);
	}

	// after hydration: the prerendered page shows the loading board, the browser then continues the
	// stored Sudoku or makes a new one
	onMount(() => {
		try {
			const saved = JSON.parse(localStorage.getItem(KEY) ?? 'null');
			if (saved?.puzzle?.solution?.length === 81 && saved.entries?.length === 81) {
				puzzle = saved.puzzle;
				level = saved.puzzle.difficulty;
				grid = { entries: saved.entries, notes: saved.notes ?? Array(81).fill(0) };
				hintsUsed = saved.hintsUsed ?? 0;
				elapsed = saved.elapsed ?? 0;
				showWrong = !!saved.showWrong;
				selected = grid.entries.indexOf('0');
			}
		} catch {
			// storage blocked or broken: start fresh
		}
		if (!puzzle) newPuzzle('medium');
	});

	$effect(() => {
		const snapshot = { puzzle, entries: grid.entries, notes: grid.notes, hintsUsed, elapsed, showWrong };
		if (!snapshot.puzzle) return;
		try {
			localStorage.setItem(KEY, JSON.stringify(snapshot));
		} catch {
			// private mode: the training still works, it just doesn't survive a reload
		}
	});

	// the clock runs while the page is in view and the Sudoku isn't solved; it is only for you
	const running = $derived(!!puzzle && !solved && !generating);
	$effect(() => {
		if (!running) return;
		const id = setInterval(() => {
			if (document.visibilityState === 'visible') elapsed += 1000;
		}, 1000);
		return () => clearInterval(id);
	});

	// ---------- playing ----------

	function change(next: Grid) {
		history.push(grid);
		steps++;
		grid = next;
		open = null;
	}

	function enter(digit: number) {
		if (!puzzle || solved || selected === null || puzzle.givens[selected] !== '0') return;
		const i = selected;
		if (notesMode && digit) {
			if (grid.entries[i] === '0') change(toggleNote(grid, i, digit));
			return;
		}
		change(place(grid, i, grid.entries[i] === String(digit) ? 0 : digit));
	}

	function erase(filledOnly = false) {
		if (!puzzle || selected === null || puzzle.givens[selected] !== '0' || (filledOnly && grid.entries[selected] === '0')) return;
		change(place(grid, selected, 0));
	}

	function undo() {
		const before = history.undo(grid);
		if (before) ((grid = before), steps++, (open = null));
	}

	function redo() {
		const after = history.redo(grid);
		if (after) ((grid = after), steps++, (open = null));
	}

	/** Every empty cell gets the candidates its row, column and box leave as notes. */
	function fillNotes() {
		if (!puzzle || solved) return;
		const cands = candidates(toCells(grid.entries));
		change({ entries: grid.entries, notes: cands.map((m, i) => (grid.entries[i] === '0' ? m : 0)) });
	}

	// ---------- hints ----------

	function askHint() {
		if (!puzzle || solved) return;
		if (!open) {
			const next = findHint(grid.entries, puzzle.solution);
			if (!next) return;
			open = { hint: next, depth: 1, index: 0 };
			hintsUsed++;
		} else if (open.depth === 1) {
			open = { ...open, depth: 2 };
		}
	}

	function go(by: number) {
		if (!open) return;
		open = { ...open, index: Math.min(open.hint.steps.length - 1, Math.max(0, open.index + by)) };
	}

	/** Carries the hint out: its eliminations come off the notes, then the digit goes in. */
	function applyHint() {
		if (!open || !lastStep) return;
		if (lastStep.technique === 'mistake') {
			let next = grid;
			for (const i of lastStep.cells) next = place(next, i, 0);
			change(next);
			return;
		}
		const notes = [...grid.notes];
		for (const s of open.hint.steps) for (const { cell, mask } of s.removed) notes[cell] &= ~mask;
		const { cell, digit } = lastStep.place!;
		selected = cell;
		change(place({ entries: grid.entries, notes }, cell, digit));
	}

	function onkeydown(event: KeyboardEvent) {
		if (!puzzle || solved) return;
		const el = event.target as HTMLElement;
		if (el.closest('input, textarea, select, [contenteditable]')) return;
		const mod = event.ctrlKey || event.metaKey;
		if (mod && event.key.toLowerCase() === 'z') {
			event.preventDefault();
			return event.shiftKey ? redo() : undo();
		}
		if (mod && event.key.toLowerCase() === 'y') {
			event.preventDefault();
			return redo();
		}
		if (mod || event.altKey) return;
		if (event.key.startsWith('Arrow')) {
			event.preventDefault();
			selected = move(selected ?? 0, event.key);
			(document.querySelector(`[data-cell="${selected}"]`) as HTMLElement | null)?.focus();
		} else if (/^[1-9]$/.test(event.key)) {
			event.preventDefault();
			enter(Number(event.key));
		} else if (event.key === 'Backspace' || event.key === 'Delete' || event.key === '0') {
			event.preventDefault();
			erase(true);
		} else if (event.key.toLowerCase() === 'n') {
			notesMode = !notesMode;
		} else if (event.key.toLowerCase() === 'h') {
			askHint();
		} else if (event.key === 'Escape') {
			open = null;
		}
	}

	const TECHNIQUES = $derived([
		{
			name: tr('Letztes freies Feld', 'Full house'),
			level: 1,
			text: tr('In einer Zeile, Spalte oder einem Block fehlt nur noch eine Ziffer.', 'A row, column or box is missing just one digit.')
		},
		{
			name: tr('Versteckter Einer', 'Hidden single'),
			level: 1,
			text: tr('Eine Ziffer hat in einer Zeile, Spalte oder einem Block nur noch ein mögliches Feld.', 'A digit has only one possible cell left in a row, column or box.')
		},
		{
			name: tr('Nackter Einer', 'Naked single'),
			level: 1,
			text: tr('Ein Feld sieht schon acht verschiedene Ziffern, also bleibt nur eine.', 'A cell already sees eight different digits, so only one is left.')
		},
		{
			name: tr('Zeigendes Paar', 'Pointing'),
			level: 2,
			text: tr('Kann eine Ziffer in einem Block nur in einer Zeile stehen, fällt sie im Rest dieser Zeile weg.', 'If a digit can only be in one row of a box, it goes from the rest of that row.')
		},
		{
			name: tr('Block-Linien-Reduktion', 'Box/line reduction'),
			level: 2,
			text: tr('Kann eine Ziffer in einer Zeile nur in einem Block stehen, fällt sie im Rest des Blocks weg.', 'If a digit can only be in one box within a row, it goes from the rest of that box.')
		},
		{
			name: tr('Nacktes Paar', 'Naked pair'),
			level: 2,
			text: tr('Zwei Felder mit denselben zwei Möglichkeiten: Die beiden Ziffern fallen überall sonst in der Einheit weg.', 'Two cells with the same two options: those digits go from the rest of the unit.')
		},
		{
			name: tr('Verstecktes Paar', 'Hidden pair'),
			level: 3,
			text: tr('Zwei Ziffern passen nur in dieselben zwei Felder: Dort fällt alles andere weg.', 'Two digits fit only the same two cells: everything else goes from those cells.')
		},
		{
			name: tr('Nackter Dreier', 'Naked triple'),
			level: 3,
			text: tr('Wie das nackte Paar, mit drei Feldern und drei Ziffern.', 'Like the naked pair, with three cells and three digits.')
		},
		{
			name: 'X-Wing',
			level: 3,
			text: tr('Eine Ziffer hat in zwei Zeilen genau dieselben zwei Spalten: In diesen Spalten fällt sie sonst überall weg.', 'A digit has the same two columns in two rows: it goes from the rest of those columns.')
		}
	]);
</script>

<svelte:window {onkeydown} />

<svelte:head>
	<title>Sudoku-Training · Games · mrxmrq</title>
	<meta name="description" content={tr(
			'Sudoku lernen: Tipps, die den nächsten logischen Schritt erklären, von einfachen Einern bis X-Wing. Ohne Zeitdruck und ohne Bestenliste.',
			'Learn Sudoku: hints that explain the next logical step, from simple singles to X-Wing. No pressure and no leaderboard.'
		)} />
</svelte:head>

<GameShell {game} eyebrow={tr('Training', 'Training')} jumps={false}>
	{#snippet status()}
		{#if puzzle}
			<Stat label={tr('Stufe', 'Level')} value={DIFFICULTY_NAMES[puzzle.difficulty]} />
			<Stat label={tr('Zeit', 'Time')} value={fmtTime(elapsed, false)} />
			<Stat label={tr('Tipps', 'Hints')} value={hintsUsed} />
		{/if}
	{/snippet}

	{#snippet aside()}
		<a class="back" href="/games/sudoku/?play=choice">{tr('← Zum Sudoku', '← Back to Sudoku')}</a>
		<Pad
			n={9}
			{counts}
			{notesMode}
			{canUndo}
			{canRedo}
			disabled={!puzzle || solved}
			ondigit={enter}
			onerase={() => erase()}
			onnotes={() => (notesMode = !notesMode)}
			onundo={undo}
			onredo={redo}
		/>
		<div class="tools">
			<button class="btn small" disabled={!puzzle || solved} onclick={fillNotes}>{tr('Alle Kandidaten notieren', 'Note all candidates')}</button>
			<label class="switch">
				<input type="checkbox" bind:checked={showWrong} />
				{tr('Falsche Ziffern sofort zeigen', 'Show wrong digits right away')}
			</label>
		</div>
		<div class="new" role="group" aria-label={tr('Neues Training-Sudoku', 'New training Sudoku')}>
			<p class="eyebrow">{tr('Neues Sudoku', 'New Sudoku')}</p>
			<div class="levels">
				{#each LEVELS as l (l)}
					<button class="btn small" data-tone={l === level ? game.tone : undefined} disabled={generating} onclick={() => newPuzzle(l)}>{DIFFICULTY_NAMES[l]}</button>
				{/each}
			</div>
		</div>
		<p class="help soft">
			{tr(
				'Training zählt für keine Bestenliste, Serie oder Münzen. Tastatur: 1–9, Pfeile, Entf, N für Notizen, H für einen Tipp.',
				'Training counts for no leaderboard, streak or coins. Keyboard: 1–9, arrows, Delete, N for notes, H for a hint.'
			)}
		</p>
	{/snippet}

	<div class="play">
		{#if !puzzle || generating}
			<div class="loading" aria-busy="true" aria-label={tr('Wird erstellt', 'Being made')}><span class="skeleton"></span></div>
		{:else}
			<div class="stack">
				<Board
					givens={puzzle.givens}
					entries={grid.entries}
					notes={grid.notes}
					{selected}
					conflicts={clashes}
					{wrong}
					disabled={solved}
					{area}
					{marked}
					{struck}
					{target}
					onselect={(i) => (selected = i)}
				/>
	
				<div class="coach" class:on={!!open} aria-live="polite">
					{#if solved}
						<p class="done">
							{hintsUsed
								? tr(`Gelöst in ${fmtTime(elapsed, false)} mit ${hintsUsed} ${hintsUsed === 1 ? 'Tipp' : 'Tipps'}.`, `Solved in ${fmtTime(elapsed, false)} with ${hintsUsed} ${hintsUsed === 1 ? 'hint' : 'hints'}.`)
								: tr(`Gelöst in ${fmtTime(elapsed, false)}, ganz ohne Tipp!`, `Solved in ${fmtTime(elapsed, false)}, without a single hint!`)}
						</p>
						<button class="btn small" data-tone={game.tone} onclick={() => newPuzzle()}>{tr('Nächstes Sudoku', 'Next Sudoku')}</button>
					{:else if open && step}
						<header>
							<span class="eyebrow">
								{#if open.depth === 1}{tr('Tipp', 'Hint')}{:else}{techniqueName(step.technique, tr)}{#if open.hint.steps.length > 1}<span class="count"> · {tr('Schritt', 'Step')} {open.index + 1}/{open.hint.steps.length}</span>{/if}{/if}
							</span>
							<button class="close" aria-label={tr('Tipp schließen', 'Close hint')} onclick={() => (open = null)}>×</button>
						</header>
						<p>{open.depth === 1 ? nudge(step, tr) : explain(step, tr)}</p>
						<div class="row">
							{#if open.depth === 1}
								<button class="btn small" data-tone="gold" onclick={askHint}>{tr('Erklärung zeigen', 'Explain it')}</button>
							{:else if open.hint.steps.length > 1}
								<button class="btn small" disabled={open.index === 0} onclick={() => go(-1)}>{tr('← Zurück', '← Back')}</button>
								{#if open.index < open.hint.steps.length - 1}
									<button class="btn small" data-tone="gold" onclick={() => go(1)}>{tr('Weiter →', 'Next →')}</button>
								{/if}
							{/if}
							{#if open.depth === 2 && open.index === open.hint.steps.length - 1}
								<button class="btn small" data-tone="emerald" onclick={applyHint}>
									{lastStep?.technique === 'mistake' ? tr('Falsche löschen', 'Erase wrong ones') : tr('Eintragen', 'Fill in')}
								</button>
							{/if}
						</div>
					{:else}
						<div class="row">
							<button class="btn small" data-tone="gold" onclick={askHint}>{tr('Tipp', 'Hint')}</button>
							<span class="soft">{tr('Erst ein Hinweis, wo du schauen sollst, dann die ganze Erklärung.', 'First where to look, then the full explanation.')}</span>
						</div>
					{/if}
				</div>
			</div>
		{/if}
	</div>
</GameShell>

<section id="techniken" class="band teeth" data-band="night" aria-labelledby="techniques-h">
	<BandDeco stars seed={31} count={4} />
	<div class="wrap">
		<div class="band-head" use:reveal>
			<div>
				<h2 id="techniques-h" class="h-band">{tr('Die Techniken', 'The techniques')}</h2>
				<p class="soft">{tr('Von leicht nach schwer. Die Tipps nennen immer die einfachste, die gerade weiterhilft.', 'From easy to hard. Hints always name the easiest one that helps right now.')}</p>
			</div>
		</div>
		<ul class="techniques">
			{#each TECHNIQUES as t (t.name)}
				<li class="box flat" use:reveal>
					<h3>{t.name}</h3>
					<span class="tag">{t.level === 1 ? tr('Grundlage', 'Basic') : t.level === 2 ? tr('Mittel', 'Medium') : tr('Fortgeschritten', 'Advanced')}</span>
					<p>{t.text}</p>
				</li>
			{/each}
		</ul>
	</div>
</section>

<style>
	.play {
		/* the board leaves room for the coach below it, so the whole thing fits one screen on desktop */
		--room: calc(100svh - var(--header-h) - var(--nav-h) - 330px);
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 12px;
		width: 100%;
	}

	.loading .skeleton {
		display: block;
		width: min(560px, 88vw);
		aspect-ratio: 1;
	}

	/* board and coach share one width: the board's */
	.stack {
		display: grid;
		gap: 12px;
		width: fit-content;
		max-width: 100%;
	}

	.coach {
		/* the text wraps to the board's width instead of widening it */
		contain: inline-size;
		display: grid;
		gap: 8px;
		min-height: 52px;
		padding: 10px 12px;
		background: var(--white);
		color: var(--ink);
		box-shadow: var(--outline-thin);
	}

	.coach.on {
		box-shadow: inset 0 0 0 3px var(--gold);
	}

	.coach header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
	}

	.coach .eyebrow {
		margin: 0;
	}

	.count {
		opacity: 0.75;
	}

	.coach p {
		margin: 0;
		font-weight: 600;
		line-height: 1.45;
	}

	.coach .done {
		font-weight: 800;
	}

	.row {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 6px 10px;
	}

	.row .soft {
		flex: 1 1 200px;
		font-size: 0.85rem;
		font-weight: 600;
	}

	.close {
		width: 32px;
		height: 32px;
		padding: 0;
		border: 0;
		background: none;
		color: inherit;
		font-size: 1.4rem;
		line-height: 1;
		cursor: pointer;
	}

	.back {
		display: inline-block;
		margin-bottom: 14px;
		font-weight: 800;
	}

	.tools,
	.new {
		display: grid;
		gap: 8px;
		margin-top: 14px;
	}

	.switch {
		display: flex;
		align-items: center;
		gap: 8px;
		font-weight: 700;
		cursor: pointer;
	}

	.switch input {
		width: 20px;
		height: 20px;
		accent-color: var(--lapis);
	}

	.new .eyebrow {
		margin: 0;
	}

	.levels {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 6px;
	}

	/* phones: four levels in a row */
	@media (max-width: 1099px) and (min-width: 480px) {
		.levels {
			grid-template-columns: repeat(4, minmax(0, 1fr));
		}
	}

	.help {
		margin: 14px 0 0;
		font-size: 0.82rem;
		font-weight: 600;
	}

	@media (max-height: 800px) and (min-width: 1100px) {
		.help {
			display: none;
		}
	}

	/* phones: the board as big as the width allows, the coach right below it */
	@media (max-width: 1099px) {
		.play {
			--room: 600px;
		}
	}

	.techniques {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(min(100%, 260px), 1fr));
		gap: 16px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.techniques li {
		display: grid;
		align-content: start;
		gap: 6px;
	}

	.techniques h3 {
		margin: 0;
	}

	.techniques p {
		margin: 0;
		font-weight: 600;
	}

	.tag {
		justify-self: start;
		padding: 2px 8px;
		font-size: 0.8rem;
		font-weight: 800;
		box-shadow: inset 0 0 0 2px color-mix(in srgb, currentColor 30%, transparent);
	}
</style>
