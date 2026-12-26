"""Network-free parser, deduplication, filtering and outage checks."""
from datetime import date
import json
import unittest
from unittest.mock import patch
from urllib.parse import urlparse

from tools import collect as c


def rss(title="Introducing Gemini 9", link="https://example.org/item", when="2026-05-02", text=""):
    return (f"<rss><channel><item><title>{title}</title><link>{link}</link><pubDate>{when}</pubDate>"
            f"<description>{text}</description></item></channel></rss>").encode()


class CollectTests(unittest.TestCase):
    def read(self, raw, name="openai"):
        return c.records(raw, c.BY_ID[name], "2026-12-25")

    def test_source_ids_and_urls(self):
        self.assertEqual(len(c.SOURCES), len(c.BY_ID))
        for s in c.SOURCES:
            for k in ("home", "url"):
                u = urlparse(s[k])
                self.assertEqual(u.scheme, "https")
                self.assertTrue(u.hostname)
                self.assertFalse(u.username)

    def test_saved_metadata_contract(self):
        snapshot = json.loads(c.SNAPSHOT.read_text(encoding="utf-8"))
        self.assertEqual(set(snapshot["status"]), set(c.BY_ID))
        known = set()
        for row in snapshot["items"]:
            self.assertEqual(set(row), {"id", "title", "url", "authors", "source", "date", "seen",
                                       "kind", "mods", "topics", "qf"})
            self.assertNotIn(row["id"], known)
            self.assertIn(row["source"], c.BY_ID)
            self.assertEqual(urlparse(row["url"]).scheme, "https")
            known.add(row["id"])

    def test_finance_gate_is_two_way(self):
        self.assertEqual(self.read(rss("Liquidity and stock returns"), "fed"), [])
        [ml] = self.read(rss("Machine learning in earnings calls"), "fed")
        self.assertIn("研报与财报", ml["qf"])
        [generic] = self.read(rss("Time series forecasting on industrial equipment"))
        self.assertEqual(generic["qf"], [])
        self.assertIn("时序与表格", generic["mods"])
        [pricing] = self.read(rss("Testing deep hedging in option pricing"))
        self.assertIn("定价与对冲", pricing["qf"])

    def test_announcement_vs_card(self):
        self.assertEqual(self.read(rss())[0]["kind"], "模型发布")
        self.assertEqual(self.read(rss("Introducing GPT‑9"))[0]["kind"], "模型发布")
        self.assertIn("视频", self.read(rss("Stable Video 4D 2.0"))[0]["mods"])
        self.assertIn("音频", self.read(rss("Introducing Voice Design v4"))[0]["mods"])
        self.assertEqual(self.read(rss("GPT-9 System Card"))[0]["kind"], "政策与安全")
        self.assertEqual(self.read(rss("Introducing a benchmark for Gemini"))[0]["kind"], "数据与评测")

    def test_ambiguous_terms_are_not_financial_results(self):
        for title, body in [
            ("Opening a new office", "10k seats and 10,000 local users."),
            ("Audit Starvation", "Trading off accuracy against cost."),
            ("Evidence Grounding", "10K documents, each with 10K examples."),
            ("Probabilistic optimization", "Comparing value at risk with expected shortfall."),
            ("Renewable sparse tensor", "Forecasting demand over a portfolio of sensors."),
        ]:
            with self.subTest(title=title):
                self.assertEqual(self.read(rss(title, text=body))[0]["qf"], [])
        self.assertIn("研报与财报", self.read(rss("Analyzing SEC filings and 10‑K reports"))[0]["qf"])

    def test_q_fin_requires_ai_method(self):
        def papers(title):
            xml = ('<feed><entry><id>http://arxiv.org/abs/2610.12345v1</id>'
                   f'<published>2026-10-10</published><title>{title}</title></entry></feed>')
            return self.read(xml.encode(), "ax-q-fin")
        self.assertEqual(papers("Optimal contract design without martingale representation"), [])
        self.assertEqual(papers("A diffusion model for pricing options"), [])
        self.assertIn("定价与对冲", papers("Deep hedging with neural networks")[0]["qf"])

    def test_software_tags_require_a_release_url(self):
        for source in ("chronos", "timesfm", "qlib"):
            homepage = c.BY_ID[source]["home"]
            [release] = self.read(rss("v1.2", link=homepage + "/tag/v1.2"), source)
            self.assertEqual(release["kind"], "工程与开源")
            self.assertEqual(release["qf"], ["研究工具"] if source == "qlib" else [])
            with self.assertRaises(ValueError):
                self.read(rss("v1.2", link="https://example.org/tag/v1.2"), source)

    def test_dates_and_retention(self):
        self.assertEqual(c.as_date("Tue, 22 Dec 2026 18:34:00 GMT"), "2026-12-22")
        self.assertEqual(c.as_date("12/17/26"), "2026-12-17")
        self.assertEqual(c.as_date("2026-12"), "2026-12")
        self.assertEqual(self.read(rss(when="2026-12-28")), [])
        self.assertEqual(self.read(rss(when="2015-01-01")), [])
        with self.assertRaises(ValueError):
            self.read(rss(when="2026-02-29"))
        with self.assertRaises(ValueError):
            self.read(rss(link="javascript:void(0)"))

    def test_abstract_can_flag_but_is_not_in_snapshot(self):
        [row] = self.read(rss("A benchmark", text="Machine learning in stock markets. Private test text."), "fed")
        self.assertIn("因子与预测", row["qf"])
        self.assertNotIn("Private test text", json.dumps(row))
        self.assertNotIn("abstract", row)

    def test_defensive_parsing(self):
        for body in (b'<!DOCTYPE x [ <!ENTITY y "x"> ]><rss/>', b"<html/>", b"<rss/>"):
            with self.assertRaises(ValueError):
                self.read(body)

    def test_arxiv_dedup_versions(self):
        def version(v):
            xml = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry>'
                   f'<id>http://arxiv.org/abs/2610.12345v{v}</id><published>2026-10-10T00:00:00Z</published>'
                   '<title>Machine learning for stock returns</title><author><name>Student</name></author>'
                   '<summary>Held out</summary></entry></feed>')
            return self.read(xml.encode(), "ax-q-fin")
        old = c.merge([], version(1), "2026-10-11")
        [new] = c.merge(old, version(2), "2026-10-13")
        self.assertEqual(new["seen"], "2026-10-11")
        self.assertEqual(new["url"], "https://arxiv.org/abs/2610.12345v2")
        self.assertEqual(new["authors"], "Student")
        self.assertEqual(old[0]["id"], new["id"])
        self.assertEqual(new["source"], "ax-q-fin")

    def test_crossref_dates_and_corrections(self):
        w = dict(type="journal-article", DOI="10.1234/HELLO", title=["Deep learning in option pricing"],
                 published={"date-parts": [[2027, 1]]})
        w["published-online"] = {"date-parts": [[2026, 12]]}
        rows = [w, dict(w, **{"update-to": [{}]}), dict(w, title=["Erratum to a study"])]
        [row] = self.read(json.dumps({"message": {"items": rows}}).encode(), "qf")
        self.assertEqual(row["date"], "2026-12")
        self.assertEqual(row["url"], "https://doi.org/10.1234/hello")

    def test_html_entries_and_anchor_identity(self):
        page = (b'<li><a href="/a"><h3>New article</h3></a><time>Dec 8, 2026</time></li>'
                b'<article><time>Dec 7, 2026</time><h3><a href="/b">Second article</a></h3></article>')
        rows = self.read(page, "claude-news")
        self.assertEqual([(r["title"], r["date"]) for r in rows],
                         [("New article", "2026-12-08"), ("Second article", "2026-12-07")])
        page = (b'<article><h2 id="date-2026-12-02">Date</h2><h3 id="one">First</h3>'
                b'<h2 id="date-2026-12-01">Date</h2><h3 id="two">Second</h3></article>')
        one, two = self.read(page, "deepseek")
        self.assertNotEqual(one["id"], two["id"])
        self.assertEqual(one["date"], "2026-12-02")
        self.assertEqual(two["date"], "2026-12-01")

    @patch("tools.collect.time.sleep")
    @patch("tools.collect.now", return_value="2026-12-25T00:00:00+00:00")
    def test_outage_does_not_erase_previous_results(self, clock, pause):
        before = c.refresh({}, [c.BY_ID["openai"]], lambda s: rss())
        clock.return_value = "2026-12-26T00:00:00+00:00"
        def fetch(s):
            return b"<html/>" if s["id"] == "openai" else rss(link="https://example.org/new")
        after = c.refresh(before, [c.BY_ID["openai"], c.BY_ID["hf"]], fetch)
        self.assertEqual(len(after["items"]), 2)
        self.assertFalse(after["status"]["openai"]["ok"])
        self.assertTrue(after["status"]["hf"]["ok"])
        self.assertEqual(after["status"]["openai"]["success"], before["updated"])
        self.assertEqual(after["status"]["openai"]["checked"], after["updated"])

    def test_bounded_window(self):
        count = c.cap(c.BY_ID["openai"])
        rows = [dict(id=str(i), source="openai", date=date(2026, 1, 1).isoformat()) for i in range(count+3)]
        self.assertEqual(len(c.merge([], rows, "2026-10-01")), count)
