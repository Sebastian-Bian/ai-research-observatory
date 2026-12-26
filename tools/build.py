"""Validate public records and generate static pages and two independent feeds."""
from datetime import date, datetime, timezone
from email.utils import format_datetime
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
DIST = ROOT / 'dist'
SITE = 'https://sebastian-bian.github.io/ai-research-observatory/'
FIELDS = 'id date title original org kind relevance level summary change evidence limit transfer test lesson'.split()


def read(key):
    return json.loads((DATA / (key + '.json')).read_text(encoding='utf8'))


TAX = read('taxonomy')


def checkurl(value):
    if not isinstance(value, str) or re.search(r'[\s<>"\\\x00-\x1f]', value):
        raise ValueError('Malformed link')
    u = urlsplit(value)
    if u.scheme != 'https' or not u.hostname or u.username is not None:
        raise ValueError('Unsafe link')
    return value


def identity(url):
    """Collapse revisions for arXiv, keep distinct subpages for release anchors."""
    u = urlsplit(checkurl(url))
    host = u.hostname.removeprefix('www.').replace('kimi.ai', 'kimi.com')
    match = re.search(r'/(?:abs|pdf|html|papers)/(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?$', u.path)
    if host in ('arxiv.org', 'huggingface.co') and match:
        return 'arxiv/' + match[1]
    if host == 'doi.org':
        return host + u.path.lower().rstrip('/')
    return host + u.path.rstrip('/') + ('#' + u.fragment if u.fragment and not u.fragment.startswith('page=') else '')


def title_key(title):
    return re.sub(r'[^\w]', '', title.casefold())


def tags(row):
    if row['kind'] not in TAX['kind']:
        raise ValueError(row['kind'])
    for name in ('mods', 'topics', 'qf', 'tasks'):
        values = row.get(name, [] if name == 'tasks' else None)
        if not isinstance(values, list) or not set(values) <= set(TAX[name]) or len(set(values)) != len(values):
            raise ValueError(f"Unknown or duplicate {name} in {row['id']}: {values}")


def validate(cards):
    seen, urls = set(), set()
    for c in cards:
        if any(not isinstance(c.get(k), str) or not c[k].strip() for k in FIELDS):
            raise ValueError(f"Incomplete review {c.get('id')}")
        if not re.fullmatch('[a-z0-9-]+', c['id']) or c['id'] in seen:
            raise ValueError('Duplicate or unsafe ID: ' + c['id'])
        seen.add(c['id'])
        tags(c)
        d = date.fromisoformat(c['date'])
        if d > datetime.now(timezone.utc).date() or not re.fullmatch('0[0-9]|1[012]', c['lesson']):
            raise ValueError('Check date and lesson: ' + c['id'])
        if c['level'] not in TAX['level'] or c['relevance'] not in TAX['relevance']:
            raise ValueError('Check evidence: ' + c['id'])
        if (c['relevance'] == '通用') != (not c['qf']):
            raise ValueError('Check QF tags: ' + c['id'])
        if not c.get('links') or any(not r['name'].strip() or not checkurl(r['url']) for r in c['links']):
            raise ValueError('Add a named primary source')
        key = identity(c['links'][0]['url'])
        if key in urls:
            raise ValueError('Duplicate primary source: ' + key)
        urls.add(key)
    return urls


def assemble():
    cards = []
    for file in sorted((DATA / 'reviews').glob('*.json')):
        cards.extend(json.loads(file.read_text(encoding='utf8')))
    task_map = read('model-tasks')
    for c in cards:
        if c['id'] in task_map:
            c['tasks'] = task_map[c['id']]
    urls = validate(cards)
    ids = {c['id'] for c in cards}
    titles = {title_key(c['original']) for c in cards}
    if set(task_map) - ids:
        raise ValueError('Unknown model ID in model-tasks.json')
    desks = read('desks')
    if [desk['name'] for desk in desks] != TAX['qf']:
        raise ValueError('Missing QF desk')
    inbox, sources, manual = read('inbox'), read('sources'), read('manual')
    datetime.fromisoformat(inbox['updated'])
    for src in sources:
        checkurl(src['home'])
        checkurl(src['url'])
        src.update(inbox['status'].get(src['id'], dict(ok=False, success='', count=0, error='未同步')))
    for entry in manual:
        checkurl(entry['url'])
    known = {s['id'] for s in sources}
    items = []
    for item in inbox['items']:
        tags(item)
        if item['id'] in ids or not re.fullmatch('[a-z0-9-]+', item['id']):
            raise ValueError('Duplicate item or invalid ID')
        key = identity(item['url'])
        if item['source'] not in known or key in urls or title_key(item['title']) in titles:
            continue
        ids.add(item['id'])
        urls.add(key)
        items.append(item)
    return dict(cards=sorted(cards, key=lambda x: x['date'], reverse=True), items=items,
                sources=sources, manual=manual, desks=desks, taxonomy=TAX, updated=inbox['updated'])


def rss(dataset, finance=False):
    root = ET.Element('rss', version='2.0')
    channel = ET.SubElement(root, 'channel')
    label = 'AI × QF' if finance else 'AI 前沿'
    ET.SubElement(channel, 'title').text = 'AI Atlas · ' + label
    ET.SubElement(channel, 'link').text = SITE + ('#qf' if finance else '')
    ET.SubElement(channel, 'description').text = '精选研读及最新收录。自动分类的题录仍待核查。'
    for group in (dataset['cards'], dataset['items']):
        filtered = [c for c in group if not finance or c['qf']]
        for item in sorted(filtered, key=lambda c: (c.get('seen', ''), c['date']), reverse=True)[:80]:
            entry = ET.SubElement(channel, 'item')
            review = 'summary' in item
            ET.SubElement(entry, 'title').text = ('[研读] ' if review else '[题录] ') + item['title']
            ET.SubElement(entry, 'link').text = SITE + '#read/' + item['id'] if review else item['url']
            ET.SubElement(entry, 'guid', isPermaLink='false').text = 'ai-atlas-' + item['id']
            ET.SubElement(entry, 'description').text = ' · '.join(filter(bool, (
                item['date'], item.get('org') or item.get('source'), item['kind'],
                ' / '.join(item['qf']), item.get('summary', '自动收录，尚未研读'))))
            if item.get('seen'):
                ET.SubElement(entry, 'pubDate').text = format_datetime(datetime.fromisoformat(item['seen']))
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def main():
    data = assemble()
    shutil.copytree(ROOT / 'site', DIST, dirs_exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    (DIST / 'dataset.js').write_text('window.DATA=' + payload + ';\n', encoding='utf8')
    (DIST / '.nojekyll').touch()
    for finance in (False, True):
        (DIST / ('qf.xml' if finance else 'feed.xml')).write_bytes(rss(data, finance))
    print({k: len(v) for k, v in data.items() if isinstance(v, list)})


if __name__ == '__main__':
    main()
