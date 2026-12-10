"""Apply the supplied editorial migration to the saved pre-update glossary."""
from pathlib import Path
import copy
import html
import json
import re

CONTENT = Path(__file__).resolve().parent / 'philosophy'
spec = (CONTENT / 'glossary-update.md').read_text(encoding='utf-8')
baseline = json.loads((CONTENT / 'glossary-before-update.json').read_text(encoding='utf-8'))
old = {entry['name']: entry for entry in baseline}
sections = dict(re.findall(r'^## ([^\n]+)\n(.*?)(?=^## |\Z)', spec, re.M | re.S))
retain = re.findall(r'^- (.+)$', sections['Retain'], re.M)
remove = re.findall(r'^- (.+)$', sections['Remove from the main glossary'], re.M)
sources = {
    'Philosophical Corpus': [{'name': 'Foundations', 'url': '/philosophy/foundations'}],
    'Tenebrosa': [{'name': 'Litterae Tenebrarum', 'url': '/philosophy/tenebrosa'}],
}
sources['Both'] = sources['Philosophical Corpus'] + sources['Tenebrosa']

def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')

def definitions(section):
    return re.findall(r'^### ([^\n]+)\n\n(.*?)(?=^### |\Z)', section, re.M | re.S)

def new_entry(name, definition, corpus):
    names = name.split(' / ')
    if name.endswith(', the'):
        names = [name.removesuffix(', the')]
    return {'name': name, 'id': slug(names[0]), 'definition_html': '<p>' + html.escape(definition.strip(), quote=False) + '</p>',
            'corpus': corpus, 'sources': copy.deepcopy(sources[corpus]), 'related': [],
            **({'alias_names': names} if len(names) > 1 else {})}

entries = []
tenebrosa = (CONTENT / 'litterae-tenebrarum.md').read_text(encoding='utf-8')
both_candidates = {'Act', 'Acausality', 'Freedom', 'Relation', 'Residue', 'Self-Closure', 'Sovereignty', 'Tiamat', 'Will'}
for name in retain:
    entry = copy.deepcopy(old[name])
    entry['corpus'] = 'Both' if name in both_candidates and re.search(r'\b' + re.escape(name) + r'\b', tenebrosa, re.I) else 'Philosophical Corpus'
    entries.append(entry)

ocean = copy.deepcopy(old['Black Ocean'])
alias = re.search(r'Black Ocean:.*?“([^”]+)”', sections['Consolidate'])[1]
ocean.update(definition_html='<p>' + html.escape(alias, quote=False) + '</p>', corpus='Philosophical Corpus')
entries.append(ocean)
qliphoth = copy.deepcopy(old['Qliphoth'])
qliphoth.update(name='Qliphah / Qliphoth', aliases=[old['Qliphah']['id']], alias_names=['Qliphah', 'Qliphoth'], corpus='Philosophical Corpus')
entries.append(qliphoth)

for name, definition in definitions(sections['Replace or extend existing entries']):
    assert definition.startswith('**Both.** ')
    entry = new_entry(name, definition.removeprefix('**Both.** '), 'Both')
    entry['id'] = old[name]['id']
    entries.append(entry)
for section, corpus in [('Add: philosophical corpus', 'Philosophical Corpus'), ('Add: Tenebrosa trilogy', 'Tenebrosa')]:
    entries.extend(new_entry(name, definition, corpus) for name, definition in definitions(sections[section]))

by_name = {entry['name']: entry for entry in entries}
aliases = {name: entry for entry in entries for name in entry.get('alias_names', [entry['name']])}
relationships = {
    'Black Ocean': ['Tiamat'], 'Qliphah / Qliphoth': ['Sephiroth', 'Tree'],
    'Seal': ['Sealing', 'Name', 'Holder'], 'Sealing': ['Seal', 'Cut'],
    'Name': ['Self-Holding', 'Self-Naming', 'Holder'], 'Self-Holding': ['Name', 'Holding', 'Ouroboros'],
    'Salt': ['Sediment', 'Residue', 'Repetition'], 'Sediment': ['Salt', 'Residue'],
    'Holder': ['Master', 'Holding'], 'Master': ['Holder', 'Dictation', 'Bondage'],
    'Cut': ['Crack'], 'Crack / Rima': ['Cut', 'Encounter'],
    'Holding': ['Self-Holding', 'Mutual Holding', 'Living Continuity', 'Preservation of Traces', 'Preservation of Unity'],
    'Freedom and Power': ['Freedom', 'Sovereignty'], 'Alchemical Death': ['Nigredo'],
    'Second, the': ['Encounter', 'Echo'], 'Shared Act': ['Synergy'],
    'White Desert': ['Albedo', 'Nobody'], 'Nigredo / Black Work': ['Alchemical Death', 'Albedo'],
    'Rubedo / Red Work': ['Encounter', 'Albedo'], 'Renewal': ['Repetition', 'Fidelity', 'Synergy'],
}
for name, related in relationships.items():
    by_name[name]['related'] = [{'name': target, 'url': '/philosophy/glossary#' + aliases[target]['id']} for target in related]

# Link only author-supplied "See ..." text in changed/new definitions. Retained
# definition HTML is never regenerated or changed by cross-reference handling.
for entry in entries:
    if entry['name'] in retain or entry['name'] == 'Qliphah / Qliphoth':
        continue
    def see_reference(match):
        pattern = r'\b(' + '|'.join(re.escape(name) for name in sorted(aliases, key=len, reverse=True)) + r')\b'
        phrase = re.sub(pattern, lambda m: f'<a href="/philosophy/glossary#{aliases[m[0]]["id"]}">{m[0]}</a>', match[1])
        return 'See ' + phrase + '.'
    entry['definition_html'] = re.sub(r'See ([^.<]+)\.', see_reference, entry['definition_html'])

entries.sort(key=lambda entry: entry['name'].casefold())
assert len(entries) == len({entry['id'] for entry in entries})
archive = [copy.deepcopy(old[name]) for name in remove]
for filename, data in [('glossary.json', entries), ('glossary-archive.json', archive)]:
    (CONTENT / filename).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'Public entries: {len(entries)}; retained verbatim: {len(retain)}; archived: {len(archive)}; merged anchor: #qliphah -> #qliphoth.')
