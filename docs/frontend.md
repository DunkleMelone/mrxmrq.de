# Frontend

SvelteKit 2 + Svelte 5 (runes), TypeScript, built with `adapter-static`. All pages are prerendered; dynamic data comes from `/data/` (see [architecture.md](architecture.md)).

## Routes

| Route | File | Content |
|---|---|---|
| `/` | `src/routes/+page.svelte` | Portfolio: hero, the walk through the projects (`src/lib/portfolio/`, see [Portfolio](#portfolio-srclibportfolio)), toolbox, BitFrost Studio and contact |
| `/games/` | `src/routes/games/+page.svelte` | Games hub: browser games (from `src/lib/games.ts`, with today's status for accounts) |
| `/games/wordle/`, `/games/sudoku/`, `/games/pixelsweeper/`, `/games/snake/`, `/games/puzzles/` | `src/routes/games/<id>/+page.svelte` | the browser games (`src/lib/games/`, see [games.md](games.md)) |
| `/games/sudoku/training/` | `src/routes/games/sudoku/training/+page.svelte` | Sudoku training: puzzles made in the browser, explained hints, practising single techniques, a tutorial per technique, no server (see [games.md](games.md#sudoku-training)) |
| `/games/pixel-quiz/`, `host/`, `play/?lobby=…` | `src/routes/games/pixel-quiz/` | Pixel-Quiz: lobby list, hosting, the game (`src/lib/games/quiz/`, see [games.md](games.md#pixel-quiz)) |
| `/games/chess/`, `play/?game=…`, `tournament/?t=…`, `player/?name=…` | `src/routes/games/chess/` | Schach: modes, ranking and own statistics; lobby and game; tournament; profile (`src/lib/games/chess/`, see [games.md](games.md#schach)) |
| `/games/pixel-pasch/`, `play/?game=…`, `tournament/?t=…` | `src/routes/games/pixel-pasch/` | Pixel-Pasch: lobbies, tournaments, best games, own statistics; lobby and game; tournament (`src/lib/games/pasch/`, see [games.md](games.md#pixel-pasch)) |
| `/games/pixel-ships/`, `play/?game=…` | `src/routes/games/pixel-ships/` | Pixel-Ships: modes, open lobbies, the commanders, leaderboard and own statistics; lobby (commander, fleet) and game (`src/lib/games/ships/`, see [games.md](games.md#pixel-ships)) |
| `/games/stadt-land-fluss/`, `play/?game=…` | `src/routes/games/stadt-land-fluss/` | Stadt, Land, Fluss: lobbies, templates; lobby (categories, rules), rounds, voting, results and the end (`src/lib/games/slf/`, see [games.md](games.md#stadt-land-fluss)) |
| `/games/[game]/` | `src/routes/games/[game]/` | "kommt bald" page of every planned game in `GAMES` (none right now; `handleUnseenRoutes` in `vite.config.ts` allows it to be empty) |
| `/bestenliste/` | `src/routes/bestenliste/+page.svelte` | the all-time records of Wordle, Sudoku, Zip, Pixelsweeper and Snake: a tile per game, then each game's "Allzeit" boards (see [games.md](games.md#bestenliste-page)) |
| `/gamecenter/`, `quests/`, `spieler/`, `profil/?name=…` | `src/routes/gamecenter/` | Gamecenter: balance, slot machine, today's quests, rewards, bookings; quests; player list; profile (`src/lib/gamecenter/`, see [gamecenter.md](gamecenter.md)) |
| `/account/` | `src/routes/account/+page.svelte` | login, sign-up, recovery; logged in: settings, export, deletion (`src/lib/account/`, see [accounts.md](accounts.md)) |
| `/pixel-kino/`, `room/?r=…` | `src/routes/pixel-kino/` | Pixel-Kino: open or join a room; the room with player, controls, people and chat (`src/lib/games/kino/`, see [kino.md](kino.md)) |
| `/pixel-link/` | `src/routes/pixel-link/+page.svelte` | Pixel-Link: create short links, own links, "Link prüfen" (`src/lib/links/`, see [links.md](links.md)) |
| `/pixel-link/[status]/` | `src/routes/pixel-link/[status]/` | pages for dead short links (`unbekannt`, `abgelaufen`, `aus`, `zu-viele`, `fehler`), shown by nginx under `/s/<code>`; server `load`, so they work under that address |
| `/minecraft/` | `src/routes/minecraft/+page.svelte` | project list, grouped |
| `/minecraft/[slug]/` | `src/routes/minecraft/[slug]/` | project overview |
| `/minecraft/[slug]/spieler/` | `src/routes/minecraft/[slug]/spieler/` | player page (`?name=` / `?uuid=`) |
| `/aio1/`, `/aio2/`, `/aio3/` | `src/routes/aio1/` … `aio3/` | secret scenes for the cooler's LCD, without header and footer, linked from nowhere (`src/lib/aio/`, see [aio.md](aio.md)) |
| `/impressum/`, `/datenschutz/` | `src/routes/impressum/`, `src/routes/datenschutz/` | legal pages (noindex) in `LegalText`; operator details from `app/.env` via `src/lib/legal.ts`, the build stops while one is missing |

Wrong addresses and failed page loads show `src/routes/+error.svelte` in the site's layout, in both languages. The adapter writes it as `404.html` (a client-rendered fallback), and nginx serves that with `error_page 404`, so a wrong address stays a real 404.

Shared layout: `src/routes/+layout.svelte` (header, footer, page transitions, scroll handling), `src/routes/Header.svelte` (navigation), `src/routes/layout.css` (design system).

### Navigation

`src/lib/nav.ts` is the one place for the site's links; header, footer and layout read from it:

- `SECTIONS`: the header tabs (Portfolio, Games, Bestenliste, Minecraft, Pixel-Link, Pixel-Kino), each with an accent `tone`; `items` become the header dropdown and the section's footer column (Games from `GAMES` in `src/lib/games.ts`, Minecraft from the project registry, running first, at most five), `all` is the closing "Alle …" link; `banded` pages run straight into the footer band
- `ACCOUNT` (the Konto button in the header), `GAMECENTER` (no tab: the coins in the header lead there, see [gamecenter.md](gamecenter.md#frontend)), `LEGAL`, and `FOOTER_GROUPS` (sections with items, then "Mehr")
- `also`: further path prefixes of a section (Pixel-Link's `/s/`, where its status pages appear)
- `planned: true` marks a placeholder page ("bald" in menus and footer), `live: true` a running Minecraft server; `separate: true` draws a line above an item in the header menu (Downloads below the browser games)

Header: flat since 13 Nov 2026, no frames: the tabs stand in the bar as text, the current one gets a wash of its section's tone and a 3px bar of it underneath (the Konto button the same); theme, language, coins and account are icons and text with a soft wash under the pointer (the coins show the number before the coin, right-aligned, so the room kept for longer balances stays on the left); Games and Minecraft open a dropdown on hover or with the caret button (keyboard and touch; Escape and a click outside close it). Signed in, the coins (`CoinPill`) stand where the account name would be; they are about 60px wider below 1350px, so with them the tabs get their own row from 1295px (`.bar:has(.pill)`). Six tabs, logo, the theme and language buttons and the account need about 1340px in one row, so the header is wider than the page content (its own `--wrap` of 1340px, times `--pix-grow` when app.html snapped the pixel font larger on a scaled screen) and steps down: up to 1350px the account button shows only its icon (above that a name is cut at 7 characters, the full one in the title), up to 1250px the tabs move closer, up to 1225px the tabs get their own centred row under logo and buttons (dropdowns stay; `--header-h` in `layout.css` is 112px from here down), up to 760px the phone version: not sticky (`--header-h` is 0 there), no dropdowns, the hub pages `/games/` and `/minecraft/` list everything, the tab strip scrolls sideways, fades out at the edge that has more and keeps the current tab in view (only the strip moves). These widths are only the guess for the first paint: `fit()` in Header.svelte measures logo, tabs and buttons; when they need more than the bar has but the window has the room, the bar grows to fit (inline `max-width`), and only when the window is too narrow does it set `html[data-header=stacked]` (tabs in their own row, `--header-h` 112px).

### Footer

`src/lib/components/SiteFooter.svelte` is the compact footer of every page: brand, the `FOOTER_GROUPS` columns from `src/lib/nav.ts` (Games, Minecraft, Mehr; lists longer than four links run in two columns, below 1060px two per row where they fit; "Mehr" stays one list, below 1060px one row) and the disclaimer in one line. A page can add a slim context strip with jump links and players:

```ts
import { useFooter } from '$lib/footer.svelte';
useFooter(() => ({ links: [{ href: '#events', label: 'Letzte Events' }], slug, players, updatedAt }));
```

The context is set in an effect, so only in the browser (prerendered pages never share it), and cleared when the page is left. Players appear as a row of heads (at most ten, sorted by play time, then "+N") with a search field whose results drop down.

`[slug]` routes are prerendered once per project through `entries()` in their `+page.ts`, which reads the registry. Unknown slugs return 404.

### Adding a Page

1. Create `src/routes/<name>/+page.svelte`; use `PageHero` (plain pages) or `McHero` + bands (`.band`) for the title block and the content.
2. Add it to `src/lib/nav.ts`: a new section, an item of an existing one, or a link under "Mehr". Header and footer pick it up. Write every visible text in both languages (`tr('…', '…')`, see [Languages](#languages-german--english)).
3. Links inside the site should end with `/` (`trailingSlash: 'always'`). Asset paths are absolute (`paths.relative: false` in `vite.config.ts`), because nginx serves the Pixel-Link status pages under other addresses.

**A new game:** add it to `GAMES` in `src/lib/games.ts` with `planned: true`; it appears in the header menu, the footer and on `/games/`, and `routes/games/[game]` serves its "kommt bald" page. Once it is built, create `src/routes/games/<id>/+page.svelte` (with `GameShell`, `Leaderboard` and `PlayerStats` from `src/lib/games/`) and set `planned: false`. The server side is described in [games.md](games.md#frontend).

### Languages (German / English)

German is the site's language, English the second one. The **DE/EN** button in the header (next to the sky button) switches and stores the choice in `localStorage` (`lang`); without a choice the browser's languages decide (German if any of them is German, otherwise English). The legal pages stay German, the binding version; English visitors get a note above them.

- **How it works:** every page is prerendered in German. `+layout.svelte` switches to the visitor's language right after hydration (so the prerendered HTML and the first render always match). For English visitors an inline script in `app.html` sets `html.lang-wait`, which keeps the page invisible until the switch (at most 1.5 s, see `layout.css`), so German never flashes. `document.documentElement.lang` follows the language.
- **Texts sit where they are used**, both languages side by side: `tr('Spiel starten', 'Start game')` from `src/lib/i18n.ts`. It reads the language state (a `SvelteMap`, so plain `.ts` modules and the node tests can use it), so templates, `$derived` values and getters update on a switch. A string computed once (module level, a message stored in a variable) keeps the language it was made in; that is fine for messages, not for labels.
- **Tables of texts** (module-level constants): `texts({ left: ['ist gegangen', 'left'] })` gives an object whose values are getters; `withTexts({ id, tone }, { label: [de, en] })` adds fixed fields. Never copy such objects with a spread (`{ ...obj }` freezes the language); `Object.assign` onto them or keep the reference. Larger records use getters (`get name() { return tr(…) }`, see `games.ts`, `nav.ts`, `ships/rules.ts`).
- **Nothing around it may move on a switch:** header and footer keep their size in both languages. The account label in the header is always 7 characters wide; footer texts of different length sit in `Both` (`src/lib/components/Both.svelte`), which stacks both versions in one place and hides the other one, so the box has the size of the longer. Use it wherever a switch would otherwise shift a layout.
- **Dates and numbers:** `locale()` gives `de-DE` or `en-GB` for `Intl` and `toLocale…String`; never hard-code `'de-DE'`.
- **English text style:** typographic apostrophes (`don’t`) and quotes (“…”), so the strings need no escaping.
- **Texts from the API** (errors, refusals, close reasons, board titles and columns, guest names "Gast · …") stay German on the server. `st(text)` from `src/lib/server-text.ts` translates them in the browser from `src/lib/server-text-en.ts`: first the exact text, then patterns for texts with names or numbers. `errorText()` and the game sockets (`socket.svelte.ts`) apply it on their own; data shown elsewhere is wrapped in `st()`. **A new or changed message in `app/api` needs its English line in `server-text-en.ts`**, otherwise it shows in German.
- **Minecraft:** the names of metrics, boards and extras come from the exporter in German and follow the language through `st()` (`localize` in `minecraft/api.ts`); project and group texts have an `en` entry in `projects.json` (`localized()` in `registry.ts`). Block, item, mob and advancement names and death messages are written by the exporter from `minecraft-de.json` and stay German for now.

## Design System

Defined in [`src/routes/layout.css`](../app/src/routes/layout.css). Style: warm paper background, pixel look with notched outlines instead of rounded corners, Minecraft colours as accents. Inspired by craftattack.one.

The Minecraft pages are built from **bands**: full-width sections, each in one colour, separated by pixel teeth. Inside them sit **boxes** (pixel cards with a stepped drop shadow), often filled with a tone. Order used on a project page: hero in the project tone → night (key figures) → gold (fun fact) → grass (online) → ender (events) → paper (leaderboards) → ender footer with a grass edge.

### Tokens

| Token | Value / use |
|---|---|
| `--paper`, `--paper-2`, `--shade` | background, secondary background, warm shadow |
| `--ink`, `--ink-soft`, `--white` | text, secondary text, card background |
| `--primary`, `--secondary`, `--accent`, `--danger`, `--focus` | roles: grass (brand, links that lead on), diamond, gold (selection, #1, stickers), redstone (problems), focus ring |
| `--grass` `--emerald` `--diamond` `--gold` `--redstone` `--lava` `--sky` `--amethyst` `--pink` `--lapis` `--dirt` `--ender` | accent colours ("tones"); the light ones share a similar OKLCH lightness and keep ≥ 6.4:1 contrast with `--on-tone`; `lapis`, `dirt`, `ender` are dark and carry light text |
| `--line` | outlines, borders, separator lines |
| `--hard` | hard offset shadows (buttons, hovered cards) |
| `--night`, `--night-fg` | the dark band (`data-band="night"`) and its text |
| `--drop` | stepped pixel drop shadow of boxes and buttons |
| `--bevel` | Minecraft-style bevel (light top edge, dark bottom edge) of tone boxes, tone buttons and stickers |
| `--teeth` | height of the pixel teeth between bands |
| `--on-tone` | text on tone-coloured backgrounds (always dark) |
| `--px` | pixel unit of outlines (3px) |
| `--outline`, `--outline-thin` | notched pixel border (box-shadow) |
| `--shadow`, `--shadow-lift` | resting card shadow, hover shadow |
| `--ease`, `--fast`, `--slow` | motion |
| `--nightfall` | 0 by day, 1 by night; a registered `<number>` (`@property`) that the sky transitions |
| `--dusk` | duration and easing of the sunset/sunrise |
| `--sky-wash`, `--sun`, `--sun-rim`, `--sun-glow`, `--moon`, `--moon-shade`, `--moon-glow`, `--star`, `--cloud` | the sky at the top of the pages |
| `--wrap`, `--gutter`, `--space-block`, `--space-band`, `--gap` | layout |
| `--hero-text-max` | widest the page header text may get without running behind the floating blocks |
| `--font-display` | Monocraft (headings, numbers, labels) |
| `--pix-2` … `--pix-12` | the only sizes for Monocraft text (N × 9px), see below |
| `--font-body` | Bricolage Grotesque (text) |

### Dark Mode

- The dark theme redefines the colour tokens (`--paper`, `--paper-2`, `--shade`, `--ink`, `--ink-soft`, `--white`, `--line`, `--hard`, `--sky-wash`) and sets `--nightfall: 1`; tones stay the same.
- Without a choice it follows the system (`prefers-color-scheme`, also live while the page is open). The sky button in `Header.svelte` sets `data-theme="light|dark"` on `<html>` and stores it in `localStorage` (`theme`).
- The switch is the site's signature: `Sky.svelte` (in every page header) and the button follow `--nightfall`, which transitions, so the square sun sets on an arc while the moon rises and the stars come out (and back). The page itself cross-fades into the new colours with a view transition; during it (`html.theme-switch`) the sky and the button have their own `view-transition-name` and stay live instead of being faded as snapshots. Everything is CSS on the theme attribute, so the sky always matches the theme, also before hydration.
- An inline script in `src/app.html` applies the stored theme before the first paint, so there is no flash.
- In `layout.css` the dark tokens exist twice: inside `@media (prefers-color-scheme: dark)` for `:root:not([data-theme='light'])` and for `:root[data-theme='dark']`. Change both when adjusting dark colours.
- In the dark theme `--hard` is a translucent black, so drop shadows darken whatever band they sit on instead of adding a brown block.
- Rules for new styles: use `--line` (not `--ink`) for borders and outline shadows, `--hard` for offset shadows, `--on-tone` for text on `--tone` backgrounds, `--white` for card backgrounds. Then both themes work automatically.

### Tones

`data-tone="<name>"` sets `--tone` (the colour), `--tone-soft` (a light tint) and `--tone-fg` (text on the tone: dark, light for `ender` and `dirt`) for an element and its children. Components use these instead of fixed colours, e.g. boards, tiles, bars and swatches.

In the dark theme, bands become deep, still saturated tints of their tone (`oklch(from var(--tone) 0.3 …)`, `color-mix` as fallback; gold and lava are shifted to amber, dark yellow looks olive); text turns light; tone-filled boxes keep their bright colour. Bands shade slightly towards the bottom, the night band is a night sky; big headings in bands get a hard pixel shadow in a darker shade of the band.

### Utility Classes

| Class | Use |
|---|---|
| `.wrap` | centred content column with side gutter |
| `.section` | vertical spacing between sections |
| `.section-title` | heading row (`h2` + optional `small`) |
| `.band` (+ `data-tone` / `data-band="night"`, `.teeth`, `.tight`) | full-width coloured section; `.teeth` bites into the band above |
| `.band-head`, `.h-band`, `.h-hero`, `.eyebrow` | band heading row, uppercase display headings, small uppercase label |
| `.box` (+ `data-tone`, `.flat`, `.lift`) | pixel box with drop shadow; filled with the tone if it has one |
| `.sticker` | label in a tone box |
| `.soft` | secondary text inside bands (follows the band colour) |
| `.card` | white pixel card; `a.card` lifts on hover |
| `.chip` (+ `.dot`, `.dot.pulse`) | small label / status pill |
| `.btn` (+ `data-tone`) | button or link button |
| `.input` | text input |
| `.check` | label around a checkbox and its text; every checkbox (and radio) has the same pixel look from `layout.css`: white square with a thin notched outline, checked grass with a pixel tick (radio: grass square). On/off settings use `Switch` (`src/lib/games/Switch.svelte`) instead |
| `.grid` | responsive grid; minimum column width via `--min` |
| `.swatch` | small coloured pixel square in `--tone` |
| `.skeleton` | loading placeholder with shimmer |
| `.reveal` | fade-in; stagger with `style:--i={index}` |
| `use:reveal` (`$lib/minecraft/reveal.ts`) | fade-in when scrolled into view (`.rv`/`.rv.in`); stagger with `--i`; `use:reveal={false}` keeps an element still |
| `.mono`, `.num`, `.muted`, `.visually-hidden` | typography helpers |

### Motion

- Page changes fade via the View Transitions API (`onNavigate` in `+layout.svelte`): the old page fades out in 140ms, the new one fades in with a 6px rise; the header keeps its place (`view-transition-name`). Browsers without the API switch instantly.
- Scrolling on page changes: in-page links scroll smoothly (`scroll-behavior: smooth` on `html`), but during a navigation it is set to `auto`, otherwise SvelteKit's reset to the top would visibly race up the page after the fade. On back/forward the stats arrive only after the page rendered, so the layout keeps the document as tall as the restored position needs until the content has loaded (otherwise the browser clamps the position towards the top).
- Hover lifts, `.reveal` and growing bars use `--ease`.
- Minecraft pages: floating pixel blocks in the hero (`McHero`), numbers count up (`CountUp`), boxes fade in on scroll (`use:reveal`), new events flash in, online heads pop in, the fun fact slides in.
- Parallax (`use:parallax={depth}`, `$lib/minecraft/parallax.ts`): decoration moves by `depth` × the distance scrolled (negative: faster than the page, close; positive: slower, far). Used for the hero blocks (`HeroBlocks`: close −0.9/−0.45, middle 0.55/0.8, two faint far ones ~0.9), the sky (`Sky`: clouds 0.55, stars 0.7, sun and moon 0.75) and `BandDeco` (−0.5 … 0.7). Keep it minimal: few, simple blocks. Layers visible on load start exactly in place (so the header looks the same on every screen height), all others when they are centred. Positions are cached, frames only write whole-pixel transforms. Never put text in a parallax layer.
- In-page links (`#wusstest-du`, `#bestenlisten`, …) stop below the sticky header and the fade line (`scroll-padding-top: calc(var(--header-h) + var(--fade-out))` on `html`), so the target arrives fully visible. Tab strips that scroll sideways move only themselves (no `scrollIntoView`, which would also move the page).
- Components appear and disappear with the scroll: band headings and `use:reveal` elements fade in while they scroll into view (staggered by `--i`) and fade out while they leave at the top; the fade out starts `--fade-out` (12vh) below the sticky header (`--header-h`) and is done before the element reaches it. Both directions travel 56px with the `translate` property, so hover transforms keep working. Scroll-driven (`animation-timeline: view()`) where supported; otherwise `reveal.ts` computes the same curve from the scroll position. Fully visible in between and exactly in place.
- The header text fades while the header scrolls away; the progress bar under the site header fills with the scroll position.
- No hover rotates or tilts anything; hovers lift (`translateY`).
- `prefers-reduced-motion: reduce` disables all animations and transitions.

### Fonts

**Monocraft must stay sharp.** It has 9 font pixels per em, so it is only crisp when every font pixel covers whole screen pixels:

- sizes only from `--pix-N` (18, 27, 36, 45, 54, 72, 90, 108px); never `rem` or `clamp()`, step sizes with media queries instead
- the line height must be an even number of pixels (`line-height: 1` is fine except at 27px and 45px: use 28px and 46px)
- no `em` letter-spacing (one font pixel is `calc(var(--pix-2) / 9)`), no rotation, no lasting fractional transforms (parallax only moves decoration), no synthetic bold (`font-synthesis: none` on `body`)
- labels that need to be smaller than 18px use the body font (bold, uppercase) instead
- scaled screens and zoom (125 %, 150 %, 110 % …): an inline script in `src/app.html` overrides the `--pix-N` values with the nearest size that is sharp on that screen (so they may differ from the table above by a few pixels there); it runs again when the zoom changes. Never hard-code the px values in place of the variables.
- the global `.btn.small` is a button size: a component's own small-print class must not match buttons (`.small:not(.btn)`), or their pixel font shrinks to 13.6px.

**Pixel art must stay even, too.** An image or `shape-rendering="crispEdges"` SVG shows each of its pixels on a whole number of screen pixels: the 16×16 logo at 16/32/48px, 8×8 icons (`PixelIcon`, Minecraft heads) at multiples of 8, the 7×7 avatar at multiples of 7. In between, some pixels come out a pixel wider than others. Canvases draw at whole device pixels per cell and are shown 1:1 (Snake: `fit()` in `snake/draw.ts`).

- Monocraft: `src/lib/assets/Monocraft.woff2` (OFL, license in `static/fonts/`), bundled with a hash, loaded with `@font-face` and preloaded in `+layout.svelte`.
- Bricolage Grotesque: `@fontsource-variable/bricolage-grotesque` (dev dependency, bundled at build time).

## Portfolio (`src/lib/portfolio/`)

The home page is a walk through the flagship projects of github.com/MrXMrQ (the pinned repositories and Remote-Control), oldest first. Texts follow each repository's README. The walk is wider than the rest of the site (`--wrap: 1400px` on `.journey`), with a lane on each side for the path.

| File | Content |
|---|---|
| `projects.ts` | `PROJECTS`: one entry per project (year, tone, texts in both languages as getters, highlights, tech, state, repo, extra links, picture). Screenshots live in `src/lib/assets/portfolio/` (WebP, 1280px main and 720px detail picture, converted from the repositories' `docs/`) |
| `Station.svelte` | one project: heading, the picture (`Stage`), text, highlights, tech, status, links; every other station mirrored; stacked below 900px |
| `Stage.svelte` | the picture: a window (title bar with the project's file name) around a screenshot or a drawn scene, on a slab in the project's tone, and a second smaller window in front |
| `Build.svelte` | a screenshot that puts itself together from pieces flying in from all sides (6 × 4 pieces, the second window 4 × 3) |
| `LedScene`, `SiteScene`, `RemoteScene` | drawn pictures for projects without screenshots: the LED strip and the ESP8266, the site made of its own `GamePreview`s, the Remote Control blueprint (phone, UDP and TLS channel, PC) |
| `Snake.svelte` | the path: a pixel snake beside the stops, winding across each gap to the other side, drawn up to the middle of the screen; nodes, the walker (the year) at its head; reports the active stop |
| `PixelYear.svelte` | a year as big pixel digits (SVG squares), the decoration in the gaps |
| `scroll.ts` | `use:progress`: writes the scroll progress of an element as a custom property (0 → 1 while it rises into view, optionally back to 0 while it leaves at the top) |

How it moves:

- **Putting the pictures together:** `Stage` gets `--a` (0 → 1 while it rises from 95 % to 30 % of the screen height, so the building happens in view). The window rises into place; `Build` cuts the screenshot into pieces that fly in from all sides, each from the direction it lies in (corners from the corners, edges from their edge, the middle from a random side, 220–480px away), with edges and a shadow until they sit; a faint grid marks the empty slots. The whole picture lies under the pieces and fades in at the very end, hiding their seams. The drawn scenes rise piece by piece (every `.piece` from `--dy` between `--d` and `--d + --len`). Leaving at the top takes it apart again (the bottom edge rising from 65 % to 5 % of the screen height brings `--a` back to 0, the mirror of the way in), and so does scrolling back. At `--a: 1` every offset is exactly 0; without JS and with reduced motion nothing is written and the CSS default (complete) applies.
- **Depth:** the slab behind each window (`parallax` 0.06) and the second window (−0.1) move at their own depth, the big years in the gaps (0.12) too. Text never moves in a parallax layer: headings and text fade with `use:reveal` like the rest of the site.
- **The snake:** the stops are the elements with `data-stop` in `.path`; the lanes are its side paddings (`--lane`). Below 1000px there is one lane on the left and the snake runs straight down (the walker is then a small block). Everything sits on a 12px grid: straight runs beside the stops, an S-curve (cubic Bézier, rasterised 4-connected) across each gap, drawn as one axis-parallel polyline, so `stroke-dasharray`/`-dashoffset` reveal it crisply. Each stretch has the tone of the stop it leads to. The drawn length follows the middle of the screen: straight on the runs, spread evenly over the scroll range of a curve. It rebuilds when `.path` changes size (fonts and pictures loading).
- **The backdrop** takes on the tone of the active project (`--walk-bg`, `--walk-tone`: registered `<color>`s that transition; the teeth into the hero use them too). Layers: `.journey` isolates; big years at z −1, the snake at 0, the stops above it.

Class names: the site has global `.card` and `.chip` classes (`layout.css`), so the scenes use other names (`.mini`, `.soc`).

## Minecraft Code (`src/lib/minecraft/`)

| File | Content |
|---|---|
| `types.ts` | types for the registry, `/data/` JSON and UI rows |
| `registry.ts` | build-time import of `projects.json`: `registry`, `groups`, `getProject`, `getGroup`, `groupedProjects` |
| `api.ts` | `loadProjects`, `loadSummary`, `loadPlayer`, URL helpers (`headUrl`, `downloadUrl`, `projectHref`, `playerHref`) |
| `live.svelte.ts` | `Live` class: reactive data + periodic refresh (`$effect(() => live.start())`) |
| `format.ts` | German number/date formatting, ticks → duration, cm → m/km, bytes, item ids → readable names |
| `labels.ts` | German labels for stat categories and `minecraft:custom` stats |
| `facts.ts` | fun fact recipes and `FactDeck` (draws and computes one fact at a time), see [minecraft.md](minecraft.md#fun-facts) |
| `reveal.ts` | scroll reveal action |
| `parallax.ts` | scroll parallax action for decoration |

### Components

| Component | Use |
|---|---|
| `McHero` | coloured page header (band) with sky and floating blocks (eyebrow, title, lead, extra content); also used by the Games and Konto pages |
| `BandDeco` | faint pixel squares behind a band that drift at different depths (`seed`, `count`); `stars` adds a few twinkling pixels (night bands) |
| `PlayerHead` | cached player head, falls back to a Steve placeholder |
| `StatTile` | key figure in a tone box with icon, label, counting number (or text) and hint |
| `CountUp` | number that counts up to its value |
| `PixelIcon` | 8×8 pixel icons; `METRIC_ICONS` maps metric ids, `EXTRA_ICONS` extra stats (or their kind) to icons |
| `BoardCard` | top-10 leaderboard of one metric in its tone, with ranks |
| `FunFact` | "Wusstest du?" box with "Noch einer" |
| `EventFeed` | event list (deaths, advancements, first joins) with "Mehr anzeigen" |
| `FavList` | one favourite list ("Meist abgebaut", …) |
| `HourChart` | minutes played per hour of the day |
| `StatTable` | one row per block/item or mob, one sortable column per stat category (like Minecraft's statistics screen); search, 50 per page; on phones one column at a time with chips |
| `DownloadButton` | world download with size; disabled "Welt wird vorbereitet …" state |
| `src/lib/components/PageHero` | page title block of the plain pages on a sky wash (eyebrow, title, lead, extra content) |
| `src/lib/components/Sky` | day/night sky behind a page header (sun, clouds, moon, stars); one per page |
| `src/lib/components/HeroBlocks` | floating pixel blocks on the right of a page header, three depths |
| `src/lib/components/GamePreview` | static pixel picture of a game (cards, placeholder pages) |
| `src/lib/games/GameShell` | playing area of a game: one screen high, compact header (with the jumps to leaderboards and statistics beside the title, `jumps={false}` without), side panels; sets `--room` for the board size; `nav={false}` leaves out the games row (the Pixel-Kino room) |
| `src/lib/games/Leaderboard`, `PlayerStats`, `ResultCard`, `Stat` | leaderboards from the API registry, own statistics, end of a game, header figures (see [games.md](games.md#frontend)) |
| `src/lib/games/Switch` | on/off switch in the pixel look (a checkbox with `role="switch"`, label, hint, state as a word), e.g. "In der Liste offener Lobbys zeigen" |

### Labels and Formatting

- "Alle Statistiken" on the player page has four tabs like Minecraft's statistics screen: Allgemein (custom stats as cards, grouped by unit because the values are not comparable: Aktionen, Strecken, Zeiten, Schaden; the longest group on the left), Blöcke & Items (one `StatTable` with Abgebaut, Hergestellt, Benutzt, Verbraucht, Aufgesammelt, Fallen gelassen and any unknown category as columns), Kreaturen (Erledigt, Erledigt von) and Erfolge.
- "Noch mehr Zahlen" (extras): the same `StatTile`s as the stats, one per number in its tone with an icon (`EXTRA_ICONS`), counting up, with the rank as hint.
- Stat labels in `labels.ts` are `[German, English]` pairs.
- Blocks, items and mobs get their German name from the player file (`names`, written by the exporter from `minecraft-de.json`). Unknown ids (e.g. from mods) are shown with a readable name derived from the id (`create:andesite_alloy` → `Andesite Alloy`).
- To translate another stat, add it to `CUSTOM_LABELS` in `labels.ts` (mod stats with their full id to `MOD_LABELS`).
