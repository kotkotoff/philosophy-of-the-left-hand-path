"""Build the static Philosophy section. Run with Python 3 (standard library only)."""
from pathlib import Path
import html
import hashlib
import json
import re
import posixpath
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / 'scripts' / 'philosophy'
ORIGIN = '{{SITE_ORIGIN}}'
AUTHOR = {'@id': ORIGIN + '/#author'}
CSS_BYTES = (ROOT / 'styles.css').read_text(encoding='utf-8').encode('utf-8')
STYLESHEET = 'styles.' + hashlib.sha256(CSS_BYTES).hexdigest()[:16] + '.css'
TABS = [('foundations', 'Foundations'), ('tenebrosa', 'Litterae Tenebrarum'), ('glossary', 'Glossary'), ('questions', 'Questions & Answers')]
BOOKS = dict(zip([
    'Against the Light: The Philosophy of the Left-Hand Path', 'The Black Flame: A Philosophy of Acausality',
    'Ethics of the Abyss', 'The Vanishing Point: A Left-Hand Path Reading of Philosophy',
    'The Philosophy of the Dark Name: A Left-Hand Path Onomatodoxy', 'The Natureless Act: A Left-Hand Path Metaphysics',
    'The Philosophy of the Sitra Achra', 'The Dying God: The Philosophy of the Demiurge', 'Not/One: Philosophy of Freedom'
], ['against-the-light', 'the-black-flame', 'ethics-of-the-abyss', 'the-vanishing-point', 'the-philosophy-of-the-dark-name', 'the-natureless-act', 'the-philosophy-of-the-sitra-achra', 'the-dying-god', 'not-one']))
LITERARY_LINKS = {
    'Litterae Tenebrarum: Three Manuscripts with a Commentary': '/philosophical-fiction#litterae-tenebrarum',
    'Litterae Tenebrarum': '/philosophical-fiction#litterae-tenebrarum',
    'Ostia tenebrosa: A Tractate on Will': '/philosophical-fiction#ostia-tenebrosa',
    'Ostia tenebrosa': '/philosophical-fiction#ostia-tenebrosa',
    'Glossa tenebrosa: A Diary on Holding': '/philosophical-fiction#glossa-tenebrosa',
    'Glossa tenebrosa': '/philosophical-fiction#glossa-tenebrosa',
    'Rima Tenebrarum': '/philosophical-fiction#rima-tenebrarum',
    'Philosophy of the Left-Hand Path': '/',
}

def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')

def plain(text):
    return html.unescape(re.sub('<[^>]+>', '', text))

entries = json.loads((CONTENT / 'glossary.json').read_text(encoding='utf-8'))
terms = {e['name'].lower(): e['id'] for e in entries}
terms.update({name.lower(): e['id'] for e in entries for name in e.get('alias_names', [])})
linked = set()
linked_books = set()

def inline(text, link_terms=False):
    # Protect explicit Markdown links before applying emphasis and cross-references.
    saved = []
    def save(match):
        url = match[2].replace('https://philosophy-of-the-left-hand-path.org/terms', '/philosophy/glossary')
        url = url.replace('https://philosophy-of-the-left-hand-path.org/', '/', 1)
        saved.append(f'<a href="{html.escape(url, quote=True)}">{html.escape(match[1])}</a>')
        return f'ZZLINK{len(saved)-1}ZZ'
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', save, text)
    text = html.escape(text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
    aliases = {**BOOKS, 'Not/One': 'not-one', 'The Black Flame': 'the-black-flame', 'The Dying God': 'the-dying-god'}
    # Link book titles only when emphasized or occupying an entire bibliography item.
    for title, route in sorted(aliases.items(), key=lambda x: -len(x[0])):
        escaped = html.escape(title)
        if text == escaped:
            text = f'<a href="/{route}">{text}</a>'
        else:
            text = text.replace(f'<em>{escaped}</em>', f'<em><a href="/{route}">{escaped}</a></em>')
    def literary_link(match):
        route = LITERARY_LINKS.get(html.unescape(match[1]))
        if not route or route in linked_books:
            return match[0]
        linked_books.add(route)
        return f'<em><a href="{route}">{match[1]}</a></em>'
    text = re.sub(r'<em>([^<]+)</em>', literary_link, text)
    if link_terms:
        pattern = r'\b(' + '|'.join(re.escape(k) for k in sorted(terms, key=len, reverse=True)) + r')\b'
        def cross(match):
            key = match[0].lower()
            if key in linked:
                return match[0]
            linked.add(key)
            return f'<a href="/philosophy/glossary#{terms[key]}">{match[0]}</a>'
        # Do not touch existing links, markup, or their attributes.
        text = ''.join(part if part.startswith('<') else re.sub(pattern, cross, part, flags=re.I)
                       for part in re.split(r'(<a\b[^>]*>.*?</a>|<[^>]+>)', text))
    for i, value in enumerate(saved):
        text = text.replace(f'ZZLINK{i}ZZ', value)
    return text

def markdown(source):
    out, toc = [], []
    for block in re.split(r'\n\s*\n', source.strip()):
        lines = block.splitlines()
        heading = re.match(r'^(#{1,3}) (.+)$', block)
        if heading:
            level, title = len(heading[1]), heading[2]
            anchor = slug(re.sub(r'^\d+\.\s*', '', title))
            if level == 1:
                # The page header supplies the main heading; omit
                # repeated page titles while preserving their permanent anchors.
                out.append(f'<span id="{anchor}" aria-hidden="true"></span>')
                continue
            if level in (2, 3):
                toc.append((anchor, title, level))
            out.append(f'<h{level} id="{anchor}">{html.escape(title)}</h{level}>')
        elif len(lines) > 2 and re.fullmatch(r'\|(?:\s*:?-+:?\s*\|)+', lines[1]):
            rows = [[cell.strip() for cell in line.strip().strip('|').split('|')] for line in lines]
            header = '<tr>' + ''.join(f'<th scope="col">{inline(cell)}</th>' for cell in rows[0]) + '</tr>'
            cells = ''.join('<tr>' + ''.join(f'<td>{inline(cell, True)}</td>' for cell in row) + '</tr>' for row in rows[2:])
            out.append(f'<table class="concept-comparison"><thead>{header}</thead><tbody>{cells}</tbody></table>')
        elif all(line.startswith('> ') for line in lines):
            quote = ' '.join(line[2:] for line in lines)
            out.append('<blockquote><p>' + inline(quote, True) + '</p></blockquote>')
        elif all(re.match(r'^(?:- |\d+\. )', line) for line in lines):
            kind = 'ul' if lines[0].startswith('- ') else 'ol'
            out.append(f'<{kind}>' + ''.join('<li>' + inline(re.sub(r'^(?:- |\d+\. )', '', line)) + '</li>' for line in lines) + f'</{kind}>')
        else:
            out.append('<p>' + inline(' '.join(lines), True) + '</p>')
    return '\n'.join(out), toc

def longform(source, key):
    """Use the same prose layout and native contents navigation for all texts."""
    linked.clear()
    linked_books.clear()
    body, toc = markdown(source)
    contents = '<ol>' + ''.join(f'<li class="toc-level-{level}"><a href="#{anchor}">{html.escape(title)}</a></li>' for anchor, title, level in toc) + '</ol>'
    label = dict(TABS)[key]
    return f'<div class="foundations-layout"><aside class="contents"><details open><summary>Contents</summary><nav aria-label="{label} contents">{contents}</nav></details></aside><article class="philosophy-prose">{body}</article></div>'

def book_metadata(route):
    existing = (ROOT / (route + '.html')).read_text(encoding='utf-8')
    data = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', existing, re.S)[1])
    return [item for item in data.get('@graph', []) if item.get('@type') == 'Book']

def article_metadata(key, title, books):
    url = ORIGIN + '/philosophy/' + key
    return [{'@type': 'Article', '@id': url + '#article', 'headline': title, 'author': AUTHOR,
             'inLanguage': 'en', 'mainEntityOfPage': {'@id': url + '#webpage'}, 'citation': books}]

def question_metadata(source):
    questions = []
    for match in re.finditer(r'^### ([^\n]+)\n\n(.*?)(?=\n#{1,3} |\Z)', source, re.M | re.S):
        title, answer = match.groups()
        answer = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', answer).replace('*', '')
        questions.append({'@type': 'Question', '@id': ORIGIN + '/philosophy/questions#' + slug(title),
                          'name': title, 'acceptedAnswer': {'@type': 'Answer', 'text': ' '.join(answer.split())}})
    return questions

def term_html(entry):
    anchor, name = entry['id'], html.escape(entry['name'])
    corpus = entry.get('corpus')
    aliases = ''.join(f'<span id="{alias}" aria-hidden="true"></span>' for alias in entry.get('aliases', []))
    result = f'<section class="term" id="{anchor}"' + (f' data-corpus="{corpus}"' if corpus else '') + f'>{aliases}<h2 class="term-title"><a href="#{anchor}">{name}</a></h2><div class="term-definition">{entry["definition_html"]}</div>'
    if corpus:
        assert corpus in ('Philosophical Corpus', 'Tenebrosa', 'Both')
        result += f'<p class="corpus-label">{corpus}</p>'
    for field, label in [('sources', 'Sources'), ('related', 'Related concepts')]:
        if entry.get(field):
            result += f'<p class="term-references">{label}: ' + ', '.join(f'<a href="{html.escape(item["url"], quote=True)}">{html.escape(item["name"])}</a>' for item in entry[field]) + '</p>'
    return result + '</section>\n'

def page(key, title, description, body, extra=None, faq=None):
    url = ORIGIN + '/philosophy/' + key
    graph = [
        {'@type': 'Person', **AUTHOR, 'name': 'Denys Spirin', 'email': 'denys.spirin@gmail.com'},
        {'@type': 'FAQPage' if faq is not None else 'WebPage', '@id': url + '#webpage', 'url': url, 'name': title, 'description': description,
         'author': AUTHOR, 'inLanguage': 'en', 'isPartOf': {'@id': ORIGIN + '/#website'}},
        {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Books', 'item': ORIGIN + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Philosophy', 'item': ORIGIN + '/philosophy/foundations'},
            {'@type': 'ListItem', 'position': 3, 'name': dict(TABS)[key], 'item': url}]}]
    if extra:
        graph.extend(extra)
        graph[1]['mainEntity'] = {'@id': extra[0]['@id']}
    if faq is not None:
        graph[1]['mainEntity'] = faq
    nav = ''.join(f'<a href="/philosophy/{k}"' + (' aria-current="page"' if k == key else '') + f'>{html.escape(label)}</a>' for k, label in TABS)
    template = f'''<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description, quote=True)}">
<meta name="author" content="Denys Spirin">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{url}"><link rel="sitemap" type="application/xml" href="/sitemap.xml">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/philosophy/{STYLESHEET}">
<meta property="og:title" content="{html.escape(title, quote=True)}">
<meta property="og:description" content="{html.escape(description, quote=True)}">
<meta property="og:url" content="{url}"><meta property="og:type" content="{'article' if key in ('foundations', 'tenebrosa') else 'website'}">
<meta property="og:site_name" content="Philosophy of the Left-Hand Path">
<meta property="og:image" content="{ORIGIN}/images/against-the-light-the-philosophy-of-the-left-hand-path_full-cover-480.webp">
<script type="application/ld+json">{json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, indent=2)}</script>
</head><body class="philosophy-page"><div class="wrap">
<a class="skip-link" href="#content">Skip to content</a>
<nav class="site-nav" aria-label="Primary"><div class="nav-links">
<a href="/">Books</a><a href="/philosophical-fiction">Philosophical Fiction</a><a href="/other-books">Other Books</a><a href="/philosophy/foundations" aria-current="true">Philosophy</a><a href="/articles">Articles</a><a href="/essays">Essays</a>
</div></nav>
<header class="philosophy-header"><h1 class="framework-title">Conceptual Framework</h1>
</header>
<nav class="philosophy-tabs" aria-label="Philosophy section">{nav}</nav>
<main id="content">{body}</main>
<footer data-site-footer><p>© 2026 Denys Spirin</p><p>Contact: <a href="mailto:denys.spirin@gmail.com">denys.spirin@gmail.com</a></p></footer>
<script src="/main.js?v=20261210-file-links-1" defer></script>
</div></body></html>'''
    # Canonical page links are present in static HTML, even without the Worker
    # or JavaScript. Local preview paths are used only by main.js under file://.
    def local_link(match):
        url = urlsplit('/' + html.unescape(match[2]))
        path = url.path.lstrip('/') or 'index.html'
        if not posixpath.splitext(path)[1]:
            path += '.html'
        relative = posixpath.relpath(path, 'philosophy')
        attribute = f'{match[1]}="{html.escape(urlunsplit(("", "", relative, url.query, url.fragment)), quote=True)}"'
        if match[1] == 'href' and path.endswith('.html'):
            canonical_path = '/' if path == 'index.html' else '/' + path.removesuffix('.html')
            canonical = urlunsplit(('', '', canonical_path, url.query, url.fragment))
            local = urlunsplit(('', '', relative, url.query, url.fragment))
            attribute = f'href="{html.escape(canonical, quote=True)}" data-local-href="{html.escape(local, quote=True)}"'
        return attribute
    template = re.sub(r'\b(href|src)="/([^\"]*)"', local_link, template)
    (ROOT / 'philosophy' / (key + '.html')).write_text(template, encoding='utf-8')

def build():
    (ROOT / 'philosophy').mkdir(exist_ok=True)
    # Publish the exact stylesheet with the HTML, under a content-addressed name.
    # Immutable caches cannot confuse a new CSS revision with an older one.
    (ROOT / 'philosophy' / STYLESHEET).write_bytes(CSS_BYTES)
    source = (CONTENT / 'foundations.md').read_text(encoding='utf-8')
    body = longform(source, 'foundations')
    books = []
    for route in BOOKS.values():
        books.extend(book_metadata(route))
    page('foundations', 'Foundations of the Philosophy of the Left-Hand Path',
         'Tiamat, the Cut, acausal will, the Name, natureless voluntarism, and sovereignty in the Philosophy of the Left-Hand Path by Denys Spirin.', body,
         article_metadata('foundations', 'Foundations of the Philosophy of the Left-Hand Path', books))
    source = (CONTENT / 'litterae-tenebrarum.md').read_text(encoding='utf-8')
    page('tenebrosa', 'Litterae Tenebrarum: Will, Holding and Synergy',
         'Salt, alchemy, the Name, self-holding, encounter, and synergy in Denys Spirin’s Litterae Tenebrarum, with primary sources.',
         longform(source, 'tenebrosa'), article_metadata('tenebrosa', 'Litterae Tenebrarum: Will, Holding and Synergy', book_metadata('philosophical-fiction')))
    letters = {}
    for entry in entries:
        letters.setdefault(entry['name'][0].upper(), entry['id'])
    alphabet = '<nav class="alphabet" aria-label="Glossary alphabet">' + ''.join(f'<a href="#{anchor}">{letter}</a>' for letter, anchor in letters.items()) + '</nav>'
    definitions = ''.join(term_html(e) for e in entries)
    references = '<p>Sources and context: <a href="/philosophy/foundations">Foundations</a> · <a href="/philosophy/tenebrosa">Litterae Tenebrarum</a> · <a href="/philosophy/questions">Questions and Answers</a>.</p>'
    url = ORIGIN + '/philosophy/glossary'
    defined = [{'@type': 'DefinedTerm', '@id': url + '#' + e['id'], 'url': url + '#' + e['id'], 'name': e['name'], 'description': plain(e['definition_html']), 'inDefinedTermSet': {'@id': url + '#glossary'}, **({'alternateName': e['alias_names']} if e.get('alias_names') else {})} for e in entries]
    page('glossary', 'Philosophical Glossary', 'Terms from Denys Spirin’s philosophical corpus and Litterae Tenebrarum: acausality, the Name, salt, holding, encounter, and synergy.', alphabet + references + '<div id="glossary-entries">' + definitions + '</div>', [{'@type': 'DefinedTermSet', '@id': url + '#glossary', 'name': 'Philosophy of the Left-Hand Path Glossary', 'url': url, 'creator': AUTHOR, 'hasDefinedTerm': defined}])
    source = (CONTENT / 'questions.md').read_text(encoding='utf-8')
    page('questions', 'Questions and Answers',
         'Questions and answers on acausality, freedom, the Name, cosmology, salt, holding, and synergy in the philosophical works of Denys Spirin.',
         longform(source, 'questions'), faq=question_metadata(source))
    index = ['# Philosophy of the Left-Hand Path', '', 'Author: Denys Spirin.', '',
             'Official philosophical and literary works by Denys Spirin. The conceptual framework and glossary are authoritative reference resources for this project.', '',
             '## Conceptual framework', '',
             '- [Foundations](https://philosophy-of-the-left-hand-path.org/philosophy/foundations): Complete foundational text and primary sources.',
             '- [Litterae Tenebrarum](https://philosophy-of-the-left-hand-path.org/philosophy/tenebrosa): Will, Holding and Synergy; complete text and primary sources.',
             '- [Questions and Answers](https://philosophy-of-the-left-hand-path.org/philosophy/questions): Author-supplied questions and answers on the philosophical and Tenebrosa corpora.',
             '- [Philosophical Glossary](https://philosophy-of-the-left-hand-path.org/philosophy/glossary): Definitions from the philosophical corpus and Litterae Tenebrarum, with permanent concept links.', '', '## Published philosophical books', '']
    index.extend(f'- [{title}](https://philosophy-of-the-left-hand-path.org/{route})' for title, route in BOOKS.items())
    index.extend(['', '## Other published resources', '',
                  '- [Book catalogue](https://philosophy-of-the-left-hand-path.org/): Bibliographical records and open-access editions.',
                  '- [Philosophical fiction](https://philosophy-of-the-left-hand-path.org/philosophical-fiction): Tenebrosa books and bibliographical records.',
                  '- [Other books](https://philosophy-of-the-left-hand-path.org/other-books)',
                  '- [Articles](https://philosophy-of-the-left-hand-path.org/articles)',
                  '- [Essays](https://philosophy-of-the-left-hand-path.org/essays)', ''])
    (ROOT / 'llms.txt').write_text('\n'.join(index), encoding='utf-8')

if __name__ == '__main__':
    build()
