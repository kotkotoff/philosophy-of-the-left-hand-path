import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
const source = await readFile(new URL('../src/worker.js', import.meta.url), 'utf8');
const { default: worker } = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));
const origin = 'https://philosophy-of-the-left-hand-path.org';
const env = { ASSETS: { async fetch(request) {
  let path = new URL(request.url).pathname;
  if (path === '/robots.txt' || path === '/llms.txt' || path.endsWith('.xml')) {
    return new Response(await readFile(new URL('..' + path, import.meta.url), 'utf8'), { headers: { 'content-type': 'text/plain' } });
  }
  const body = await readFile(new URL('..' + path.replace(/\.html$/, '') + '.html', import.meta.url), 'utf8');
  return new Response(body, {headers: {'content-type': 'text/html', 'X-Robots-Tag': 'all'}});
}}};
for (const [from, to] of [['/terms', '/philosophy/glossary'], ['/terms/', '/philosophy/glossary'], ['/terms.html', '/philosophy/glossary'], ['/philosophy', '/philosophy/foundations'], ['/philosophy/', '/philosophy/foundations']]) {
  for (const method of ['GET', 'HEAD']) {
    const response = await worker.fetch(new Request(origin + from + '?ref=test', {method}), env);
    assert.equal(response.status, 301);
    assert.equal(response.headers.get('location'), origin + to + '?ref=test');
  }
}
for (const key of ['foundations', 'glossary', 'tenebrosa', 'questions']) {
  const response = await worker.fetch(new Request(origin + '/philosophy/' + key), env);
  assert.equal(response.status, 200);
  const body = await response.text();
  assert(!body.includes('{{SITE_ORIGIN}}'));
  assert(body.includes(origin + '/philosophy/' + key));
  assert(!body.includes('data-canonical-href'));
  assert(!/<a\b[^>]*\shref="(?!https?:|mailto:)[^"]*\.html(?:[?#][^"]*)?"/.test(body), 'Published links must use clean URLs');
  const heading = body.match(/<h1\b[^>]*>([^<]+)<\/h1>/)[1];
  assert.equal(heading, 'Conceptual Framework');
  assert.equal(body.match(/<title>([^<]+)<\/title>/)[1], body.match(/<meta property="og:title" content="([^"]+)"/)[1]);
  if (key === 'foundations') {
    assert(/<a href="\/"[^>]*>Philosophy of the Left-Hand Path<\/a>/.test(body));
    assert(body.includes('href="/philosophy/glossary"'));
    assert(body.includes('href="#content"'));
    assert(body.includes('<main id="content">'));
  }
  assert(!response.headers.get('X-Robots-Tag')?.includes('noindex'));
}
for (const path of ['/philosophy/tenebrosa', '/philosophy/tenebrosa.html', '/philosophy/questions', '/philosophy/questions.html']) {
  for (const method of ['GET', 'HEAD']) {
    const response = await worker.fetch(new Request(origin + path, {method}), env);
    assert.equal(response.headers.get('X-Robots-Tag'), 'all');
  }
}
const robots = await (await worker.fetch(new Request(origin + '/robots.txt'), env)).text();
assert(robots.includes('Sitemap: ' + origin + '/sitemap.xml'));
assert(!robots.includes('Disallow: /'));
// Plain text resources have no origin placeholder. Their body must remain usable
// after the Worker's content inspection (returning the consumed Response fails).
const llms = await worker.fetch(new Request(origin + '/llms.txt'), env);
assert.equal(llms.bodyUsed, false);
assert((await llms.text()).startsWith('# Philosophy of the Left-Hand Path'));
console.log('PASS: Worker GET/HEAD 301 redirects, query preservation, all four 200 responses, canonical origin replacement, all published pages indexable, robots sitemap. Asset binding is simulated.');
