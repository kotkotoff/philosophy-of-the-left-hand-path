"""Browser layout and progressive-enhancement checks against a local static server."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import tempfile
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

class StaticRoutes(SimpleHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if not Path(path).suffix and path != '/':
            self.path = path + '.html'
        super().do_GET()

    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(StaticRoutes, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
screenshots = Path(tempfile.mkdtemp(prefix='lhp-philosophy-'))
try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width, height in [(1440, 1000), (390, 844)]:
            context = browser.new_context(viewport={'width': width, 'height': height})
            page = context.new_page()
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.route('https://static.cloudflareinsights.com/**', lambda route: route.abort())
            for key in ('foundations', 'glossary', 'tenebrosa', 'questions'):
                response = page.goto(base + '/philosophy/' + key, wait_until='domcontentloaded')
                assert response.status == 200
                assert page.locator('.philosophy-tabs [aria-current=page]').count() == 1
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Overflow: {key}, {width}'
                page.screenshot(path=str(screenshots / f'{key}-{width}.png'), full_page=False)
                if key in ('tenebrosa', 'questions', 'foundations'):
                    assert page.locator('article h2').count() == {'foundations': 13, 'tenebrosa': 12, 'questions': 6}[key]
                    assert page.locator('article p').nth(1).evaluate('(element) => getComputedStyle(element).textAlign') == 'justify'
                    assert page.locator('.contents').evaluate('(element) => element.scrollHeight <= element.clientHeight')
                    assert page.locator('.contents nav').evaluate('(element) => element.scrollHeight <= element.clientHeight')
                    page.locator('.contents a[href="#sources"]').click()
                    assert page.evaluate('location.hash') == '#sources'
                    if key == 'questions':
                        assert page.locator('article h3').count() == 55
                        page.locator('.contents a[href="#what-is-tiamat"]').click()
                        assert page.evaluate('location.hash') == '#what-is-tiamat'
                        assert page.locator('#what-is-tiamat').is_visible()
                        page.screenshot(path=str(screenshots / f'questions-answer-{width}.png'), full_page=False)
            page.goto(base + '/philosophy/glossary', wait_until='domcontentloaded')
            assert page.locator('.term:visible').count() == 128
            assert page.locator('input, select').count() == 0
            page.locator('.alphabet a').first.click()
            assert page.evaluate('location.hash') == '#abyss'
            page.goto(base + '/philosophy/foundations', wait_until='domcontentloaded')
            contents = page.locator('.contents details')
            page.locator('.contents summary').click()
            assert contents.get_attribute('open') is None
            page.locator('.contents summary').click()
            page.locator('.contents a').first.click()
            assert page.evaluate('location.hash') == '#tiamat'
            assert not errors, errors
            context.close()
        context = browser.new_context(java_script_enabled=False, viewport={'width': 390, 'height': 844})
        # Serve this isolated context directly from the same static files to
        # avoid Windows loopback connection reuse between browser contexts.
        def local_asset(route):
            path = ROOT / urlsplit(route.request.url).path.lstrip('/')
            if not path.suffix:
                path = path.with_suffix('.html')
            if path.is_file():
                route.fulfill(path=str(path))
            else:
                route.abort()
        context.route('**/*', local_asset)
        page = context.new_page()
        page.goto(base + '/philosophy/glossary', wait_until='domcontentloaded')
        assert page.locator('.term:visible').count() == 128
        assert page.locator('input, select').count() == 0
        page.goto(base + '/philosophy/foundations', wait_until='domcontentloaded')
        assert page.locator('article h2').count() == 13
        assert 'volumes I–IX' in page.locator('article').inner_text()
        page.goto(base + '/philosophy/tenebrosa', wait_until='domcontentloaded')
        assert page.locator('article h2').count() == 12
        assert page.locator('blockquote').inner_text() == 'The holder holds the name; the name holds the sequence.'
        assert page.locator('meta[name=robots]').get_attribute('content') == 'index, follow'
        assert page.locator('article').inner_text().endswith('See also Foundations and the glossary.')
        page.goto(base + '/philosophy/questions', wait_until='domcontentloaded')
        assert page.locator('article h3').count() == 55
        assert page.locator('meta[name=robots]').get_attribute('content') == 'index, follow'
        assert page.locator('#what-is-tiamat + p').is_visible()
        context.close()
        # Regression: opening index.html directly must not resolve navigation
        # to file:///C:/philosophy or assets to the drive root.
        context = browser.new_context()
        page = context.new_page()
        page.route('https://static.cloudflareinsights.com/**', lambda route: route.abort())
        page.goto((ROOT / 'index.html').as_uri(), wait_until='domcontentloaded')
        page.get_by_role('navigation', name='Primary', exact=True).get_by_role('link', name='Philosophy', exact=True).click()
        assert page.url == (ROOT / 'philosophy/foundations.html').as_uri()
        assert page.evaluate('getComputedStyle(document.body).backgroundColor') == 'rgb(12, 12, 12)'
        for key, label in [('tenebrosa', 'Litterae Tenebrarum'), ('questions', 'Questions & Answers'), ('foundations', 'Foundations'), ('glossary', 'Glossary')]:
            page.get_by_role('navigation', name='Philosophy section', exact=True).get_by_role('link', name=label, exact=True).click()
            assert page.url == (ROOT / f'philosophy/{key}.html').as_uri()
            assert page.locator('h1').is_visible()
            if key == 'tenebrosa':
                page.locator('article a[href="../philosophical-fiction.html#litterae-tenebrarum"]').click()
                assert page.url == (ROOT / 'philosophical-fiction.html').as_uri() + '#litterae-tenebrarum'
                page.go_back(wait_until='domcontentloaded')
                assert page.url == (ROOT / 'philosophy/tenebrosa.html').as_uri()
        assert page.locator('.term:visible').count() == 128
        page.get_by_role('navigation', name='Primary', exact=True).get_by_role('link', name='Philosophy', exact=True).click()
        page.locator('article a[href^="glossary.html#"]').first.click()
        assert page.url.startswith((ROOT / 'philosophy/glossary.html').as_uri() + '#')
        assert page.locator('.term:target').is_visible()
        page.get_by_role('navigation', name='Primary', exact=True).get_by_role('link', name='Books', exact=True).click()
        assert page.url == (ROOT / 'index.html').as_uri()
        browser.close()
    print('PASS: desktop/mobile layouts; glossary alphabet links and all definitions; TOC/anchors; content without JavaScript; actual file:// navigation from index through all four tabs, glossary cross-links, styles, and back to Books.')
    print(f'Screenshots: {screenshots}')
finally:
    server.shutdown()
