"""Offline checks for the public dataset, source identities and both RSS feeds."""
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import json
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from tools import build


NOW = datetime.now(timezone.utc).replace(microsecond=0)
TODAY = NOW.date()
YESTERDAY = TODAY - timedelta(days=1)
PAPER = TODAY.strftime('%y%m') + '.12345'


def review(slug='review', **changes):
    row = dict(id=slug, date=TODAY.isoformat(), title='研读 <A> & B', original='Example Study',
               org='Lab', kind='论文', relevance='可迁移', level='正文', summary='结论与条件',
               change='比较方法', evidence='实验口径', limit='适用范围', transfer='迁移场景',
               test='失败判据', lesson='08', mods=['语言'], topics=['推理'], qf=['研究工具'],
               links=[dict(name='正文', url='https://example.org/' + slug)])
    return dict(row, **changes)


def listing(slug, **changes):
    row = dict(id=slug, title='Inbox ' + slug, url='https://example.org/' + slug,
               source='lab', kind='论文', date=TODAY.isoformat(), seen=NOW.isoformat(),
               mods=['语言'], topics=['评测'], qf=[])
    return dict(row, **changes)


def channel(data, finance=False):
    return ET.fromstring(build.rss(data, finance=finance)).find('channel')


class ReviewTests(unittest.TestCase):
    def test_link_safety_applies_to_every_reference(self):
        for url in (None, '', 'http://example.org', '//example.org', 'javascript:void(0)',
                    'https:///empty', 'https://user@example.org', 'https://example.org/x y',
                    'https://example.org/\nnext', 'https://example.org/<tag>', r'https://x\y'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                card = review()
                card['links'].append(dict(name='附录', url=url))
                build.validate([card])
        for links in ([], [dict(name='  ', url='https://example.org')]):
            with self.subTest(links=links), self.assertRaises(ValueError):
                build.validate([review(links=links)])

    def test_publisher_and_revision_identities(self):
        urls = [f'https://arxiv.org/abs/{PAPER}v1', f'https://arxiv.org/pdf/{PAPER}v2.pdf#page=3',
                f'https://arxiv.org/html/{PAPER}', f'https://huggingface.co/papers/{PAPER}']
        self.assertEqual(len({build.identity(url) for url in urls}), 1)
        self.assertNotEqual(build.identity(urls[0]), build.identity(f'https://other.org/abs/{PAPER}'))
        self.assertEqual(build.identity('https://doi.org/10.1234/Paper/'),
                         build.identity('https://doi.org/10.1234/paper'))
        self.assertEqual(build.identity('https://www.kimi.ai/news/?ref=abc#release'),
                         build.identity('https://kimi.com/news#release'))
        self.assertNotEqual(build.identity('https://example.org/news#one'),
                            build.identity('https://example.org/news#two'))

    def test_only_primary_sources_must_be_unique(self):
        first, other = review('first'), review('other')
        first['links'][0]['url'] = f'https://arxiv.org/abs/{PAPER}'
        other['links'].append(dict(name='相关研究', url=f'https://arxiv.org/pdf/{PAPER}v2'))
        self.assertEqual(build.validate([first, other]),
                         {build.identity(c['links'][0]['url']) for c in (first, other)})
        other['links'].reverse()
        with self.assertRaises(ValueError):
            build.validate([first, other])

    def test_required_text_and_identifiers(self):
        card = review()
        for key in build.FIELDS:
            for value in (None, '   '):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    build.validate([{**card, key: value}])
        with self.assertRaises(ValueError):
            build.validate([card, review('second', id=card['id'])])
        for slug in ('not valid', '../other', 'UPPER', 'tab#id'):
            with self.subTest(slug=slug), self.assertRaises(ValueError):
                build.validate([review(slug)])

    def test_tags_dates_and_course_links(self):
        build.validate([review(lesson='00'), review('general', lesson='12', relevance='通用', qf=[])])
        for key, bad in [('date', (TODAY + timedelta(days=1)).isoformat()), ('date', 'invalid'),
                         ('lesson', '13'), ('lesson', '1'), ('kind', 'other'), ('level', 'other'),
                         ('relevance', 'other'), ('relevance', '通用'), ('qf', [])]:
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                build.validate([review(**{key: bad})])
        for key in ('mods', 'topics', 'qf', 'tasks'):
            tag = build.TAX[key][0]
            for bad in ([tag, tag], ['unknown'], tag):
                with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                    build.validate([review(**{key: bad})])


class AssemblyTests(unittest.TestCase):
    def test_published_corpus_and_cross_references(self):
        data = build.assemble()
        cards, items = data['cards'], data['items']
        self.assertTrue(cards)
        self.assertTrue(items)
        originals = [c for f in (build.DATA / 'reviews').glob('*.json')
                     for c in json.loads(f.read_text(encoding='utf8'))]
        self.assertCountEqual([c['id'] for c in cards], [c['id'] for c in originals])
        self.assertEqual([c['date'] for c in cards], sorted((c['date'] for c in originals), reverse=True))
        self.assertEqual({c['id']: c['tasks'] for c in cards if c['kind'] == '模型发布'},
                         build.read('model-tasks'))
        self.assertEqual([d['name'] for d in data['desks']], data['taxonomy']['qf'])
        self.assertEqual({tag for c in cards for tag in c['qf']}, set(data['taxonomy']['qf']))
        source_ids = {source['id'] for source in data['sources']}
        self.assertEqual(len(source_ids), len(data['sources']))
        self.assertTrue({i['source'] for i in items} <= source_ids)
        self.assertTrue({build.title_key(c['original']) for c in cards}.isdisjoint(
            build.title_key(i['title']) for i in items))
        self.assertEqual(len({row['id'] for row in cards + items}), len(cards) + len(items))
        keys = [build.identity(c['links'][0]['url']) for c in cards]
        keys.extend(build.identity(i['url']) for i in items)
        self.assertEqual(len(keys), len(set(keys)))

    def assemble_fixture(self, rows, **overrides):
        # Keep the fixture in memory so no build products or source files are changed.
        files = {'sources': [dict(id='lab', home='https://example.org', url='https://example.org/rss')],
                 'inbox': dict(updated=NOW.isoformat(), status={}, items=rows),
                 'manual': [], 'model-tasks': {}, 'desks': [dict(name=name) for name in build.TAX['qf']]}
        files.update(overrides)
        with patch.object(build, 'DATA') as root, patch.object(build, 'read', side_effect=files.__getitem__):
            root.__truediv__.return_value.glob.return_value = [root]
            root.read_text.return_value = json.dumps([review()])
            return build.assemble()

    def test_reviews_take_precedence_and_syndications_collapse_before_rss(self):
        first = listing('first', url=f'https://arxiv.org/abs/{PAPER}', qf=['研究工具'])
        rows = [listing('same-url', url='https://www.example.org/review/?ref=feed'),
                listing('same-title', title='EXAMPLE: study!'), listing('unknown', source='removed'),
                first, listing('mirror', url=f'https://huggingface.co/papers/{PAPER}'),
                listing('revision', url=f'https://arxiv.org/pdf/{PAPER}v2.pdf')]
        data = self.assemble_fixture(rows)
        self.assertEqual(data['items'], [first])
        for finance in (True, False):
            with self.subTest(finance=finance):
                self.assertCountEqual([n.findtext('guid') for n in channel(data, finance).findall('item')],
                                      ['ai-atlas-review', 'ai-atlas-first'])

    def test_invalid_cross_references(self):
        for rows in ([listing('review')], [listing('../unsafe')],
                     [listing('same'), listing('same', url='https://example.org/another')]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.assemble_fixture(rows)
        for changes in ({'model-tasks': {'missing': ['语言与推理']}}, {'desks': []}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.assemble_fixture([], **changes)


class FeedTests(unittest.TestCase):
    def test_finance_filter_routing_escaping_and_time(self):
        card = review()
        item = listing('item', title='A & B < C', url='https://example.org/?a=1&b=2', qf=['因子与预测'])
        data = dict(cards=[review('generic', relevance='通用', qf=[]), card],
                    items=[listing('other'), item])
        general, finance = channel(data), channel(data, True)
        self.assertEqual(general.findtext('link'), build.SITE)
        self.assertEqual(finance.findtext('link'), build.SITE + '#qf')
        self.assertNotEqual(general.findtext('title'), finance.findtext('title'))
        self.assertCountEqual([e.findtext('guid') for e in general.findall('item')],
                              ['ai-atlas-' + row['id'] for row in data['cards'] + data['items']])
        published, pending = finance.findall('item')
        self.assertEqual(published.findtext('link'), build.SITE + '#read/' + card['id'])
        self.assertEqual(published.findtext('title'), '[研读] ' + card['title'])
        self.assertIn(card['summary'], published.findtext('description'))
        self.assertEqual(pending.findtext('title'), '[题录] ' + item['title'])
        self.assertEqual(pending.findtext('link'), item['url'])
        self.assertIn('尚未研读', pending.findtext('description'))
        self.assertIn(item['qf'][0], pending.findtext('description'))
        self.assertEqual(parsedate_to_datetime(pending.findtext('pubDate')), NOW)
        for entry in finance.findall('item'):
            self.assertEqual(entry.find('guid').get('isPermaLink'), 'false')

    def test_reviews_by_publication_then_listings_by_discovery(self):
        data = dict(cards=[review('old', date=YESTERDAY.isoformat()), review('new')],
                    items=[listing('earlier', seen=(NOW - timedelta(hours=1)).isoformat()),
                           listing('later', date=YESTERDAY.isoformat())])
        self.assertEqual([e.findtext('guid') for e in channel(data).findall('item')],
                         ['ai-atlas-new', 'ai-atlas-old', 'ai-atlas-later', 'ai-atlas-earlier'])
        self.assertFalse(channel(dict(cards=[], items=data['items']), True).findall('item'))
