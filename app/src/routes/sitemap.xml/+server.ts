import { GAMES, gameHref } from '$lib/games';
import { registry } from '$lib/minecraft/registry';

// The pages meant to be found; lobbies, rooms and the account are noindex.
export const prerender = true;
export const trailingSlash = 'never';

const SITE = 'https://mrxmrq.de';

export function GET() {
	const paths = [
		'/',
		'/games/',
		...GAMES.filter((game) => !game.planned).map((game) => gameHref(game.id)),
		'/games/sudoku/training/',
		'/bestenliste/',
		'/gamecenter/',
		'/gamecenter/automat/',
		'/gamecenter/giga/',
		'/gamecenter/blackjack/',
		'/gamecenter/roulette/',
		'/gamecenter/quests/',
		'/gamecenter/spieler/',
		'/minecraft/',
		...registry.map((project) => `/minecraft/${project.slug}/`),
		'/pixel-link/',
		'/pixel-kino/',
		'/patchnotes/'
	];
	const urls = [...new Set(paths)].map((path) => `\t<url><loc>${SITE}${path}</loc></url>`).join('\n');
	const xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`;
	return new Response(xml, { headers: { 'content-type': 'application/xml' } });
}
