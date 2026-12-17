<script lang="ts">
	import { tr } from '$lib/i18n';
	import { LEVEL, LEVELS_PER_TIER, placeName, placeOf, TIERS, tierName } from './path';

	/**
	 * The puzzle path: six tiers of four levels, a row of blocks per tier. Reached levels
	 * are filled with the tier's material, the current one blinks and shows how far it is to the
	 * next; the best rating so far is marked. `compact`: only the current tier and the bar.
	 */
	let { rating, peak, compact = false }: { rating: number; peak: number; compact?: boolean } = $props();

	const place = $derived(placeOf(rating));
	const best = $derived(placeOf(peak));
	// Netherit goes on above its four levels: show as many as reached
	const levelsOf = (i: number) => (i === TIERS.length - 1 ? Math.max(LEVELS_PER_TIER, i === place.tierIndex ? place.level : 0, i === best.tierIndex ? best.level : 0) : LEVELS_PER_TIER);
	const levelRating = (tierIndex: number, level: number) => TIERS[tierIndex].from + (level - 1) * LEVEL;
</script>

<div class="path" class:compact>
	<div class="now">
		<span class="badge" style:--mat={place.tier.color} aria-hidden="true"></span>
		<div>
			<p class="eyebrow">{tr('Dein Platz auf dem Pfad', 'Your place on the path')}</p>
			<p class="place">{placeName(place)}</p>
			<div class="bar" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(place.progress * 100)} aria-label={tr('Weg zur nächsten Stufe', 'Way to the next level')}>
				<span style:width="{place.progress * 100}%" style:--mat={place.tier.color}></span>
			</div>
			<p class="soft small">{tr(`Noch ${place.next - rating} Punkte bis ${placeName(placeOf(place.next))}`, `${place.next - rating} points to ${placeName(placeOf(place.next))}`)}</p>
		</div>
	</div>

	{#if !compact}
		<ol class="tiers">
			{#each TIERS as tier, i (tier.id)}
				<li class="tier" class:reached={i <= place.tierIndex} style:--mat={tier.color}>
					<span class="tname">{tierName(tier)} <span class="soft">· {i === 0 ? 0 : tier.from}+</span></span>
					<ol class="levels">
						{#each { length: levelsOf(i) } as _, l (l)}
							{@const reached = i < place.tierIndex || (i === place.tierIndex && l + 1 <= place.level)}
							{@const current = i === place.tierIndex && l + 1 === place.level}
							{@const peakHere = i === best.tierIndex && l + 1 === best.level && !current}
							<li class="lv" class:reached class:current class:peak={peakHere} title={`${tierName(tier)} ${l + 1} · ${levelRating(i, l + 1)}`}>
								{#if current}<span class="sr">{tr('Du bist hier', 'You are here')}</span>{/if}
								{#if peakHere}<span class="sr">{tr('Bestwert', 'Best')}</span>{/if}
							</li>
						{/each}
					</ol>
				</li>
			{/each}
		</ol>
		<p class="soft small legend">
			<span class="key current"></span> {tr('du', 'you')}
			<span class="key peak"></span> {tr('dein Bestwert', 'your best')}
			· {tr('Jede Stufe sind 100 Wertungspunkte.', 'Every level is 100 rating points.')}
		</p>
	{/if}
</div>

<style>
	.path {
		display: grid;
		gap: 14px;
	}

	.now {
		display: flex;
		gap: 14px;
		align-items: center;
	}

	.now > div {
		flex: 1;
		display: grid;
		gap: 4px;
	}

	.now p {
		margin: 0;
	}

	.badge {
		flex: none;
		width: 48px;
		height: 48px;
		background:
			linear-gradient(135deg, color-mix(in srgb, white 35%, transparent) 0 25%, transparent 25% 75%, color-mix(in srgb, black 25%, transparent) 75%),
			var(--mat);
		box-shadow: var(--bevel), var(--outline-thin);
	}

	.place {
		font-family: var(--font-display);
		font-size: var(--pix-3);
		line-height: 1.2;
		text-transform: uppercase;
	}

	.bar {
		height: 12px;
		background: var(--paper-2);
		box-shadow: var(--outline-thin);
		margin: 2px;
	}

	.bar span {
		display: block;
		height: 100%;
		background: var(--mat);
	}

	.small {
		font-size: 0.85rem;
	}

	.tiers {
		display: grid;
		gap: 6px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.tier {
		display: grid;
		grid-template-columns: 9.5em 1fr;
		align-items: center;
		gap: 10px;
		opacity: 0.55;
	}

	.tier.reached {
		opacity: 1;
	}

	.tname {
		font-weight: 800;
		font-size: 0.9rem;
	}

	.levels {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.lv {
		position: relative;
		width: 28px;
		height: 28px;
		background: var(--paper-2);
		box-shadow: var(--outline-thin);
	}

	.lv.reached {
		background:
			linear-gradient(135deg, color-mix(in srgb, white 30%, transparent) 0 30%, transparent 30%),
			var(--mat);
	}

	.lv.current {
		outline: 3px solid var(--emerald);
		outline-offset: 2px;
		animation: blink 1.2s steps(2) infinite;
	}

	.lv.peak::after,
	.key.peak {
		content: '';
		position: absolute;
		inset: 9px;
		background: var(--gold);
		box-shadow: var(--outline-thin);
	}

	.legend {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 6px;
		margin: 0;
	}

	.key {
		position: relative;
		display: inline-block;
		width: 14px;
		height: 14px;
	}

	.key.current {
		outline: 3px solid var(--emerald);
	}

	.key.peak {
		position: static;
		display: inline-block;
	}

	.sr {
		position: absolute;
		width: 1px;
		height: 1px;
		overflow: hidden;
		clip: rect(0 0 0 0);
	}

	@keyframes blink {
		50% {
			outline-color: transparent;
		}
	}

	@media (max-width: 520px) {
		.tier {
			grid-template-columns: 1fr;
			gap: 4px;
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.lv.current {
			animation: none;
		}
	}
</style>
