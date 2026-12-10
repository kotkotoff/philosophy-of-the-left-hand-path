"""Content/SEO regression checks. Requires BeautifulSoup (pip install beautifulsoup4)."""
from pathlib import Path
import html
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from functools import cache
from urllib.parse import urlsplit, unquote
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://philosophy-of-the-left-hand-path.org'

@cache
def soup(path):
    return BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')

def normalize(value):
    return ' '.join(value.split())

entries = json.loads((ROOT / 'scripts/philosophy/glossary.json').read_text(encoding='utf-8'))
before = BeautifulSoup(''.join('<div class="term">' + entry['definition_html'] + '</div>' for entry in entries), 'html.parser')
glossary = soup(ROOT / 'philosophy/glossary.html')
assert [p.get_text() for p in before.select('.term p')] == [p.get_text() for p in glossary.select('.term-definition p')], 'Rendered glossary differs from its source'
assert len(glossary.select('.term')) == len(entries) == 128
assert [e['name'] for e in entries] == sorted((e['name'] for e in entries), key=str.casefold)
baseline = {e['name']: e for e in json.loads((ROOT / 'scripts/philosophy/glossary-before-update.json').read_text(encoding='utf-8'))}
spec = (ROOT / 'scripts/philosophy/glossary-update.md').read_text(encoding='utf-8')
retained = re.findall(r'^- (.+)$', re.search(r'^## Retain\n(.*?)^## ', spec, re.M | re.S)[1], re.M)
by_name = {e['name']: e for e in entries}
for name in retained:
    assert by_name[name]['id'] == baseline[name]['id']
    assert by_name[name]['definition_html'] == baseline[name]['definition_html'], f'Retained definition changed: {name}'
archive = json.loads((ROOT / 'scripts/philosophy/glossary-archive.json').read_text(encoding='utf-8'))
assert len(archive) == 8
for entry in archive:
    assert entry == baseline[entry['name']]
    assert entry['name'] not in by_name
merged = by_name['Qliphah / Qliphoth']
assert merged['id'] == 'qliphoth'
assert merged['definition_html'] == baseline['Qliphoth']['definition_html']
assert glossary.find(id='qliphah').find_parent('section')['id'] == 'qliphoth'
assert glossary.find(id='black-ocean') and glossary.select_one('#black-ocean a[href="/philosophy/glossary#tiamat"]')
for section in ('Replace or extend existing entries', 'Add: philosophical corpus', 'Add: Tenebrosa trilogy'):
    block = re.search(r'^## ' + re.escape(section) + r'\n(.*?)(?=^## |\Z)', spec, re.M | re.S)[1]
    for name, text in re.findall(r'^### ([^\n]+)\n\n(.*?)(?=^### |\Z)', block, re.M | re.S):
        text = text.strip().removeprefix('**Both.** ')
        rendered = BeautifulSoup(by_name[name]['definition_html'], 'html.parser').get_text()
        assert rendered == text, f'Supplied definition changed: {name}'
assert glossary.select('input, select, form[role=search]') == []
assert 'Implementation notes for Codex' not in glossary.get_text()
for key, filename in [('foundations', 'foundations.md'), ('tenebrosa', 'litterae-tenebrarum.md'), ('questions', 'questions.md')]:
    doc = soup(ROOT / 'philosophy' / (key + '.html'))
    source = (ROOT / 'scripts/philosophy' / filename).read_text(encoding='utf-8')
    # Source titles remain in metadata; page bodies intentionally omit them.
    text = re.sub(r'^# [^\n]+\n', '', source)
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    text = re.sub(r'(?m)^(?:#{1,3} |\d+\. |- |> )', '', text).replace('*', '')
    assert re.sub(r'\s+', '', text) == re.sub(r'\s+', '', doc.article.get_text()), f'{key} text changed'
    headings = doc.select('article h2, article h3')
    assert [heading.get_text() for heading in headings] == re.findall(r'^#{2,3} (.+)$', source, re.M)
    assert [link['href'] for link in doc.select('.contents a')] == ['#' + heading['id'] for heading in headings]
tenebrosa = soup(ROOT / 'philosophy/tenebrosa.html')
assert tenebrosa.select_one('blockquote').get_text().strip() == 'The holder holds the name; the name holds the sequence.'
assert tenebrosa.select_one('article a[href="/philosophy/foundations"]')
assert tenebrosa.select_one('article a[href="/philosophy/glossary"]')
for book in ('litterae-tenebrarum', 'ostia-tenebrosa', 'glossa-tenebrosa', 'rima-tenebrarum'):
    assert tenebrosa.select_one(f'article a[href="/philosophical-fiction#{book}"]')
pages = list((ROOT / 'philosophy').glob('*.html'))
titles, descriptions = set(), set()
for path in pages:
    doc = soup(path)
    stylesheet = path.parent / urlsplit(doc.select_one('link[rel=stylesheet]')['href']).path
    assert stylesheet.is_file(), f'Missing deployment stylesheet: {stylesheet}'
    css = stylesheet.read_bytes()
    assert css == (ROOT / 'styles.css').read_text(encoding='utf-8').encode('utf-8'), 'Generated stylesheet is stale'
    assert stylesheet.name == 'styles.' + hashlib.sha256(css).hexdigest()[:16] + '.css'
    assert len(doc.select('h1')) == 1
    assert not doc.select('main h1')
    ids = [node['id'] for node in doc.select('[id]')]
    assert len(ids) == len(set(ids)), f'Duplicate anchors: {path}'
    title = doc.title.string
    assert doc.h1.get_text() == 'Conceptual Framework'
    assert title == doc.select_one('meta[property="og:title"]')['content']
    description = doc.select_one('meta[name=description]')['content']
    assert title not in titles and description not in descriptions
    titles.add(title); descriptions.add(description)
    assert doc.select_one('link[rel=canonical]')['href'] == '{{SITE_ORIGIN}}/philosophy/' + path.stem
    assert doc.select_one('meta[name=robots]')['content'] == 'index, follow'
    graph = json.loads(doc.select_one('script[type="application/ld+json"]').string)['@graph']
    for entity in graph:
        assert entity.get('@type')
    assert any(e['@type'] == 'Person' and e['@id'] == '{{SITE_ORIGIN}}/#author' for e in graph)
    if path.stem in ('foundations', 'tenebrosa'):
        article = next(e for e in graph if e['@type'] == 'Article')
        assert article['mainEntityOfPage']['@id'].endswith(f'/{path.stem}#webpage')
        assert doc.select_one('meta[property="og:type"]')['content'] == 'article'
        if path.stem == 'tenebrosa':
            assert len(article['citation']) == 4
            assert any(e['@id'].endswith('#litterae-tenebrarum') for e in article['citation'])
    if path.stem == 'questions':
        faq = next(e for e in graph if e['@type'] == 'FAQPage')
        headings = doc.select('article h3')
        assert len(faq['mainEntity']) == len(headings) == 55
        for item, heading in zip(faq['mainEntity'], headings):
            assert item['@type'] == 'Question'
            assert item['name'] == heading.get_text()
            assert item['@id'].endswith('#' + heading['id'])
            paragraphs = []
            for sibling in heading.next_siblings:
                if sibling.name in ('h2', 'h3'):
                    break
                if sibling.name:
                    paragraphs.append(sibling.get_text())
            assert item['acceptedAnswer']['@type'] == 'Answer'
            assert normalize(item['acceptedAnswer']['text']) == normalize(' '.join(paragraphs)), f'FAQ answer changed: {heading.get_text()}'
    # Check every section link and all local content links, including fragments.
    for link in doc.select('a[href]'):
        url = urlsplit(link['href'])
        if url.scheme or url.netloc:
            continue
        assert not url.path.endswith('.html'), f'Noncanonical HTML href: {link["href"]}'
        if link.has_attr('data-local-href'):
            local = urlsplit(link['data-local-href'])
            assert (path.parent / local.path).is_file(), f'Broken local preview link: {local.path}'
        target = path if not url.path else (ROOT / url.path.lstrip('/') if url.path.startswith('/') else path.parent / url.path)
        if target.is_dir():
            target /= 'index.html'
        if not target.exists():
            target = target.with_suffix('.html')
        assert target.exists(), f'Broken link: {path}: {link["href"]}'
        if url.fragment:
            assert soup(target).find(id=unquote(url.fragment)), f'Broken anchor: {link["href"]}'
foundations = soup(ROOT / 'philosophy/foundations.html')
series = next(link for link in foundations.select('article a') if link.get_text() == 'Philosophy of the Left-Hand Path')
assert series['href'] == '/'
assert series['data-local-href'] == '../index.html'
assert foundations.select_one('a.skip-link')['href'] == '#content'
assert foundations.find(id='content') is not None
for name in ('sitemap.xml', 'sitemap2.xml'):
    tree = ET.fromstring((ROOT / name).read_text(encoding='utf-8'))
    locations = [n.text for n in tree.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    for key in ('foundations', 'glossary', 'tenebrosa', 'questions'):
        assert locations.count('{{SITE_ORIGIN}}/philosophy/' + key) == 1
    assert not any(u.endswith('/terms') for u in locations)
for key in ('tenebrosa', 'questions'):
    assert 'https://philosophy-of-the-left-hand-path.org/philosophy/' + key in (ROOT / 'llms.txt').read_text(encoding='utf-8')
assert 'noindex' not in (ROOT / '_headers').read_text(encoding='utf-8')
print('PASS: 128 glossary entries; 75 retained definitions unchanged; supplied additions/replacements exact; 8 archived terms; legacy Qliphah anchor; all article texts, links, metadata, FAQ, sitemaps and llms.')
