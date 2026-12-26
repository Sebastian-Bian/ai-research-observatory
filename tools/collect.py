"""Read public AI metadata. Classifications are search hints, never assessments."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import html
import json
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile
import time
from urllib.parse import urlparse, urljoin
import xml.etree.ElementTree as ET

DATA = Path(__file__).resolve().parents[1] / "data"
SOURCES = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
BY_ID = {s["id"]: s for s in SOURCES}
SNAPSHOT = DATA / "inbox.json"
LIMIT = 10_000_000

# Small, auditable vocabulary. The finance gate below is separate from a
# time-series or tabular label. An ordinary forecasting task is not finance.
AI = (r"\b(?:machine learning|deep learning|reinforcement learning|supervised learning|"
      r"deep hedging|neural (?:network|net|operator|sde|pde)|neural[- ]based|deep neural|"
      r"neural[- ]stochastic|large language|language models?|llms?|nlp|foundation models?|"
      r"transformers?|natural language processing|chatgpt|gpt[- ]?\d|finbert|bert|"
      r"generative (?:adversarial|ai|model)|autoencoders?|gradient boost\w*|xgboost|"
      r"random forests?|support vector machine|lstm|lightgbm|denoising diffusion|diffusion probabilistic|"
      r"computer vision|causal forests?|deep bsde|neuralnet\w*|graph neural|"
      r"text mining|text as data|textual analysis|sentiment analysis|generative pre.trained|deep (?:fbsde|galerkin)|pinns?|ai (?:agent|model|system)s?|long short.term memory)\b")
MODS = {
    "多模态": r"multi[- ]?modal|vision.language|\bvlms?\b|多模态",
    "语言": r"language model|text[- ]to[- ]|linguisti|\bllms?\b|reasoning model|gpt[- ]?(?:\d|live|ada)|\bchatgpt\b|gemini (?:\d|helium)|mistral (?:large|small|nano|flash)|deepseek[- ]v|kimi[- ]?k\d|claude (?:opus|sonnet|haiku|fable|mythos)|mistral \d|translation|dialogue|language processing|code generation|[ -]nlp\b|文本|大模型",
    "图像": r"\b(?:images?|visual|vision|photos?|ocr|pixels?|segmentation|pictures?|3d|rendering)\b|stable diffusion|nano banana|图像|视觉",
    "视频": r"\bvideo\w*|motion capture|cinematic|\b(?:veo|sora|genie|gemini omni) \d|视频",
    "音频": r"\baudio\w*|\bspeech|voic[ei]|\bsound\w*|transcri(?:pt|b)|\bmusic|voxtral|gemini (?:[\d.]+ )?live|gpt.live|音频|语音",
    "时序与表格": r"time[- ]series|tabular|spatiotemporal|temporal forecasting|\bforecasting\b|时序|表格",
    "具身": r"\brobot\w*|embodied|autonomous driving|locomotion|manipulation tasks?|无人驾驶|具身",
}
TOPICS = {
    "架构": r"\b(?:architecture\w*|transformers?|moe|attention|mamba|ssm|backbone|sparse experts?)\b|mixture.of.experts|state.space models?|架构",
    "数据": r"datasets?|\bcorpus\b|\bcorpora\b|synthetic data|data (?:quality|mix\w*|curation|cleaning|augmentation|generation)|annotation|data release|数据集",
    "预训练": r"pre[- ]?train|scaling laws?|预训练",
    "后训练": r"post[- ]?train|alignment|reinforcement learning|fine.?tun|distill|preference (?:learning|optimization|model)|\b(?:sft|dpo|rlhf|rlvr|grpo|lora)\b|后训练|微调",
    "推理": r"inference|reasoning|test[- ]time|decod(?:e|ing)|chain.of.thought|推理",
    "智能体": r"\bagents?\b|agentic|tool[- ](?:use|calling)|function calling|computer use|智能体",
    "检索": r"\brag\b|retriev|semantic search|image search|embedding|检索",
    "评测": r"benchmarks?|evaluat|\bevals?\b|leaderboard|assessing|assessment|reproducib|red[- ]teaming|评测",
    "可解释性": r"interpretab|explainab|feature attribution|mechanistic|circuit tracing|可解释",
    "算力与部署": r"\b(?:gpus?|tpus?|fp8|fp4|cuda|vllm|hardware|throughput|latency|kernels?|serving|memory bandwidth|aws|cloud)\b|parallelis|distribut(?:ed training|ed inference)|deploy|quantiz|accelerat|architecture search|算力|部署",
    "治理": r"safety|misalign|governance|[ -]policy|regulatory|fairness|privacy|safeguard|regulation|copyright|misuse|watermark|responsible ai|system card|监管|安全",
    "产业应用": r"enterprise|partnership|commercial|production|integrat|business|corporate|industry|adoption|industries|customer|productivity|产业",
}
QF = {
    "研报与财报": r"financial (?:document|report|statement|filing|disclosure|news|text)|annual reports?|earnings (?:calls?|announcement|surprise|forecast)|analyst (?:report|forecast|recommendation)|\b10[- ][kq]\b|\bsec filings?|corporate disclosure|财报|研报",
    "因子与预测": r"stock (?:returns?|market|price|prediction|forecast|movement|selection|ranking)|return predict|expected (?:stock |asset )?returns?|equity (?:returns?|premium|predict)|alpha (?:factor|generation|discover|mining|signal)|cross.sectional returns?|asset pricing|factor investing|financial (?:forecast|time.series|predict)|market predicti|stock trading|(?:futures|commodity|bitcoin|cryptocurrency) (?:forecast|predict|price|return)|bitcoin.s next.day direction|mid.price predict|stock traders?|股价|选股|收益预测",
    "组合与配置": r"portfolio (?:choice|management|selection|optimi|allocat|construct|return|rebalanc|strateg|risk|invest)|investment portfolios?|risk.optimized portfolios?|asset allocation|risk parity|mean.variance (?:portfolio|optimi)|portfolio weights|optimal investment|组合优化|资产配置",
    "交易与执行": r"\b(?:(?:stock |algorithmic |financial |automated |intraday |high.frequency )trading|trading (?:costs?|strategies|strategy|volume|signals?|systems?|agents?|decisions?|fees?)|limit orders?|market microstructure|market making|order books?|order flow|stock exchange|bid.ask spread|optimal execution|execution desk|algorithmic execution|transaction costs?|price impact|high.frequency finance|brokerage)\b|订单簿|高频交易",
    "定价与对冲": r"options? (?:pric|market|valuation|implied|hedg)|bond (?:pricing|valuation)|valuing bonds?|pricing (?:financial |stock |american |european |exotic )?(?:options?|derivatives?)|derivative[s]? pric|volatility surface|implied volatil|arbitrage.free|black.scholes|deep hedging|hedging (?:strateg|option|error|portfol)|risk.neutral (?:pricing|measure)|期权|对冲",
    "风险与宏观": r"market (?:risk|volatility|stress)|financial volatility|covariance forecast|realized covariance|credit card fraud|trend inflation|actuarial|insurance models?|volatility forecast|value.at.risk|expected shortfall|financial (?:risk|crisis|stability|stress)|credit (?:default|risk|spread|scoring)|bond (?:yield|returns?|prices?)|yield curve|monetary policy|inflation (?:forecast|expectation|nowcast)|systemic risk|macroeconomic|central bank|interest rate[s]? (?:forecast|model|risk|swap)|风险管理|货币政策",
}
FINANCE = (r"\b(?:financial markets?|stock markets?|stock returns?|fintech|financial analy\w*|financial data|financial institutions?|"
           r"financial services?|financial research|financial reasoning|investment research|investment banking|"
           r"financial econometrics|quantitative investing|equity research|stock exchanges?|quant library|asset management|"
           r"cryptocurrency markets?)\b|金融|量化投资")
ANNOUNCE = (r"^(?:introduc\w*|announc\w*|launch\w*|meet|new|releas\w*|unveiling|presenting)\b|"
            r"\b(?:introduces|introducing|announces|launches)\b|"
            r"\b(?:now available|new model|release[sd]?|goes live|latest model)\b")
MODEL = (r"\bgpt[- ]?(?:\d|live|ada)|\b(?:claude (?:opus|sonnet|haiku|fable|mythos)|gemini|veo|llama|"
         r"stable (?:audio|diffusion|image|video)|voice design|voxtral|mistral|sora|gemma|nemotron|imagen|grok|"
         r"qwen|kimi[- ]?k\d|deepseek[- ]v|alphafold|alphaproof|weathernext|genie \d|model family|foundation model|language model|"
         r"video model|image model|diffusion model|audio model|reasoning model|speech model)\w*")


def searchable(text):
    return re.sub(r"[‐‑‒–—−]", "-", text)


def labels(mapping, text):
    return [name for name, pattern in mapping.items() if re.search(pattern, text, re.I)]


def classify(title, abstract, source):
    key, fmt = source["id"], source["format"]
    title = searchable(title)
    abstract = searchable(abstract)
    full = title + " " + abstract
    primary = labels(MODS, title)
    mods = primary or labels(MODS, abstract)[:3]
    topics = labels(TOPICS, title)
    if not topics:
        topics = labels(TOPICS, abstract)[:3]
    if key in {"timesfm", "chronos", "ax-series"}:
        mods = ["时序与表格"] + [m for m in mods if m != "时序与表格"]
    if not mods and key in {"ax-cs.CL", "ax-cs.CV", "ax-cs.SD", "ax-cs.RO", "eleven", "runway"}:
        mods = [{"ax-cs.CL": "语言", "ax-cs.CV": "图像", "ax-cs.SD": "音频",
                 "ax-cs.RO": "具身", "eleven": "音频", "runway": "视频"}[key]]
    # Generic news and adjacent fields must mention finance in the headline,
    # or name a concrete market task in the abstract as well as its domain.
    if key == "qlib":
        qf = ["研究工具"]
    elif key in {"timesfm", "chronos"}:
        qf = []  # A forecasting library by itself is not a financial test.
    else:
        specialist = key in {"jf", "jfe", "rfs", "qf", "sifin", "jfec", "ax-q-fin"}
        financial_title = re.search(FINANCE + r"|\b(?:finance|finllm|quantitative trading|bitcoin|earnings|credit risk|cryptoassets?|financial (?:ai|world model|forecast|boundary))\b", title, re.I)
        signals = re.findall(r"\b(?:stocks?|equity|bonds?|options?|hedging|securities|assets?|central banks?|investment|investors?|equities|trading|prices?|portfolios?|inflation|monetary|financial|volatility|macroeconomic|capital markets?)\b", abstract, re.I)
        qf = labels(QF, title)
        if specialist or financial_title or (labels(QF, abstract) and (re.search(FINANCE, abstract, re.I) or len(signals) >= 2)):
            qf = labels(QF, full)
        if not qf and (specialist or (financial_title and not re.search(r"card dispute|call cent(?:er|re)|customer support", title, re.I))):
            qf = ["研究工具"]
    if fmt in {"crossref", "daily", "arxiv", "runway"} or key in {"apple", "fed", "bis", "ecb"}:
        kind = "论文"
    elif fmt == "github":
        kind = "工程与开源"
        if key in {"sglang", "transformers"}:
            topics = ["算力与部署"]
    elif re.search(r"system card|model card|safeguard|safety|governance|privacy|safety report|policy|regulation|copyright", title, re.I):
        kind = "政策与安全"
    elif re.search(r"benchmarks?|\bevals?\b|evaluating|datasets?|leaderboard|data release|\b[\w-]+bench\b", title, re.I):
        kind = "数据与评测"
    elif re.search(r"demonstrate|in the .*api|feature|new office|on (?:aws|mistral cloud)|partnership|raises? [€$]|at mistral\b", title, re.I):
        kind = "工程与开源" if source["group"] == "工程与开源" else "产业动态"
    elif ((re.search(ANNOUNCE, title, re.I) and re.search(MODEL, title, re.I))
          or re.match(r"^(?:gpt[- ]?\d|gemini (?:omni |robotics |decision )?\d|kimi[- ]?k\d|claude (?:opus|sonnet|haiku|mythos|fable) \d|deepseek[- ]v\d|mistral \d|(?:veo|nano banana|stable video|genie|lyria|embeddinggemma|alphagenome) \d)", title, re.I)):
        kind = "模型发布"
    elif source["group"] == "工程与开源" or re.search(r"\b(?:api|sdk|open source|open.source|inference|fine.tuning|codebase|engineering|deployment|optimization|training|toolkit)\b", title, re.I):
        kind = "工程与开源"
    elif "治理" in topics:
        kind = "政策与安全"
    else:
        kind = "产业动态"
    return dict(kind=kind, mods=mods, topics=topics, qf=qf)


def clean(s):
    text = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    return " ".join(text.replace("\u200b", "").split())


def as_date(s):
    s = clean(s)
    if not s:
        return ""
    if re.match(r"^\d{4}-\d\d-\d\d(?:T|\s|$)", s):
        return s[:10]
    if re.fullmatch(r"\d{4}(-\d\d)?", s):
        return s
    for f in ("%b %d, %Y", "%B %d, %Y", "%m/%d/%y"):
        try:
            return datetime.strptime(s, f).date().isoformat()
        except ValueError:
            pass
    try:
        return parsedate_to_datetime(s).date().isoformat()
    except (TypeError, OverflowError, ValueError):
        return ""


def feed(raw, src):
    if b"<!ENTITY" in raw.upper() or b"<!DOCTYPE" in raw.upper() or b"\x00" in raw:
        raise ValueError("unsupported XML")
    if src["id"] == "ecb":
        raw = re.sub(rb"&(?!amp;|lt;|gt;|quot;|apos;|#\d+;|#x[\da-fA-F]+;)", b"&amp;", raw)
    tree = ET.fromstring(raw)
    for e in tree.iter():
        e.tag = e.tag.split("}")[-1]
    entries = tree.findall(".//entry") + tree.findall(".//item")
    if tree.tag not in {"feed", "rss", "RDF"} or not entries:
        raise ValueError("feed schema or empty")
    for e in entries:
        title = clean(e.findtext("title"))
        link = e.findtext("link") or next((a.get("href") for a in e.findall("link")
                                           if a.get("rel", "alternate") == "alternate"), None) or e.findtext("guid")
        dt = next((e.findtext(k) for k in ("published", "pubDate", "date", "updated") if e.findtext(k)), "")
        authors = ", ".join(clean(a.text) for a in e.findall("author/name") + e.findall("creator"))
        desc = clean(e.findtext("summary") or e.findtext("description"))
        if src["format"] == "arxiv":
            link = e.findtext("id")
            if not link or not re.fullmatch(r"https?://arxiv\.org/abs/\d{4}\.\d{4,5}(v\d+)?", link):
                continue
        if src["format"] == "github":
            if not link or not link.startswith(src["home"] + "/tag/"):
                continue
            title = src["name"] + " · " + title
            authors, desc = "", ""
        yield title, dt, link, authors, desc


def crossref(raw, src):
    items = json.loads(raw)["message"]["items"]
    if not items:
        raise ValueError("empty Crossref response")
    for row in items:
        if not row.get("title") or row.get("update-to"):
            continue
        if row.get("type") not in {"journal-article", "proceedings-article", "posted-content", "report", "book-chapter", "monograph"}:
            continue
        doi = row["DOI"].strip().lower()
        if src["id"] == "nber" and not doi.startswith("10.3386/w"):
            continue
        title = clean(row["title"][0])
        if re.match(r"^(?:editorial|erratum|corrigendum|correction|retract|withdraw|front matter|back matter|index to|list of|cover image|issue information|referees|acknowledg|contents\b)", title, re.I):
            continue
        parts = (row.get("published-online") or row.get("published") or {}).get("date-parts", [[]])[0]
        dt = "-".join(f"{v:02d}" for v in parts if v)
        authors = ", ".join(clean(a.get("given", "") + " " + a.get("family", a.get("name", ""))) for a in row.get("author", []))
        yield title, dt, "https://doi.org/" + doi, authors, clean(row.get("abstract"))


def daily(raw, src):
    for row in json.loads(raw):
        paper = row["paper"]
        if re.fullmatch(r"\d{4}\.\d{4,5}", paper["id"]):
            authors = ", ".join(a["name"] for a in paper["authors"] if not a.get("hidden"))
            yield paper["title"], paper["publishedAt"], "https://arxiv.org/abs/" + paper["id"], authors, clean(paper.get("summary"))


def index_page(raw, src):
    """Only match a heading, timestamp and link within one published entry."""
    body = raw.decode("utf-8")
    body = re.sub(r"<(script|svg|style)\b[^>]*>.*?</\1>|<img\b[^>]*>", "", body, flags=re.I | re.S)
    body = " ".join(re.sub(
        r"<(\w+)([^>]*)>", lambda m: "<" + m[1] + "".join(
            " " + attr for attr in re.findall(r'\b(?:href|id)="[^"]+"', m[2])) + ">", body
    ).split())
    typ = src["format"]
    if typ == "anthropic":
        for entry in re.findall(r"<(?:article|li)>.{0,25000}?</(?:article|li)>", body):
            when = re.search(r"<time>([^<]+)</time>", entry)
            if not when:
                continue
            for link, text in re.findall(r'<a href="([^"]+)">(.{0,3200}?)</a>', entry):
                heading = re.search(r"<h[123]>(.*?)</h[123]>", text)
                if heading and clean(heading[1]):
                    yield clean(heading[1]), when[1], link, "", ""
                    break
            else:
                match = re.search(r'<h[123]>\s*<a href="([^"]+)">(.*?)</a>', entry)
                if match:
                    yield clean(match[2]), when[1], match[1], "", ""
    elif typ == "stability":
        for entry in re.findall(r"<article>.*?</article>", body):
            when = re.search(r"<time>([^<]+)</time>", entry)
            title = re.search(r'<h1>\s*<a href="([^"]+)">(.*?)</a>', entry)
            if title and when:
                yield clean(title[2]), when[1], title[1], "", ""
    elif typ == "deepseek":
        for dt, article in re.findall(r'<h2 id="date-(\d{4}-\d\d-\d\d)">(.+?)(?=<h2|</article>)', body):
            for anchor, title in re.findall(r'<h3 id="([^"]+)">(.*?)</h3>', article):
                yield clean(title), dt, "#" + anchor, "", ""
    elif typ == "kimi":
        for url, title, when in re.findall(r'<a href="(/(?:en/)?blog/[^"]+)"></a>.{0,125}?<h2>([^<]+)</h2><p>(\d{4}-\d\d-\d\d)</p>', body):
            yield title, when, url, "", ""
    elif typ == "mistral":
        for entry in re.findall(r"<article>.*?</article>", body):
            match = re.search(r'<a href="([^"]+)">.*?<h2>(.*?)</h2>.*?<footer>.*?<p>([^<]+)</p>', entry)
            if match:
                yield clean(match[2]), match[3], match[1], "", ""
    elif typ == "runway":
        for when, title, details in re.findall(r"([A-Z][a-z]+ \d{1,2}, \d{4})</div></div><div><div>(.*?)</div><div>by Runway</div>(.{1,3000}?Read Paper)", body):
            link = re.search(r'<a href="([^"]+)">Read Paper', details)
            if link:
                yield clean(title), when, link[1], "", ""


def url_key(url):
    """Versioned arXiv identifiers share an identity, other anchors may be distinct."""
    if url.startswith("https://arxiv.org/abs/"):
        url = re.sub(r"v\d+$", "", url)
    return url.rstrip("/")


def records(raw, src, today):
    if len(raw) > LIMIT:
        raise ValueError("oversized source")
    parse = {"arxiv": feed, "github": feed, "feed": feed, "crossref": crossref, "daily": daily}.get(src["format"], index_page)
    valid, out = 0, {}
    for title, when, link, authors, desc in parse(raw, src):
        title = clean(title)
        dt = as_date(when)
        if not title or not link or not dt or len(title) > 600:
            continue
        try:
            date.fromisoformat(dt + "-01" * (2 - dt.count("-")))
            url = urljoin(src["home"], html.unescape(link.strip())).replace("http://", "https://", 1)
            ref = urlparse(url)
            if ref.scheme != "https" or not ref.hostname or ref.username is not None or re.search(r'[\s<>"\\\x00-\x1f]', url):
                continue
        except ValueError:
            continue
        valid += 1
        if dt > today or int(dt[:4]) < int(today[:4]) - 2:
            continue
        if src["group"] == "金融与经济" or src["id"] == "ax-series":
            if not (re.search(AI, searchable(title + " " + desc), re.I)
                    or re.search(r"\b(?:artificial intelligence|ai)\b", title, re.I)):
                continue
        uid = hashlib.sha256(url_key(url).encode()).hexdigest()[:20]
        names = clean(authors)
        if len(names) > 200:
            names = names[:185].rsplit(", ", 1)[0] + " …"
        out[uid] = dict(id=uid, title=title, url=url, authors=names, source=src["id"],
                        date=dt, **classify(title, desc, src))
    if not valid:
        raise ValueError("no valid records")
    return sorted(out.values(), key=lambda r: r["date"], reverse=True)[:cap(src)]


def cap(src):
    if src["id"] in {"ax-q-fin", "ax-series"}:
        return 180
    if src["format"] == "arxiv":
        return 125
    return 80 if src["group"] == "金融与经济" or src["id"] == "openai" else 45


def merge(old, fresh, stamp):
    rows = {r["id"]: r for r in old if r["source"] in BY_ID}
    # Keep stable canonical sources even when the same paper appears in many feeds.
    for r in fresh:
        prior = rows.get(r["id"], {})
        key = r["source"]
        if prior and key != prior["source"]:
            old_key = prior["source"]
            if (old_key == "ax-q-fin" or
                    (old_key.startswith("ax-") and (key == "daily" or not key.startswith("ax-")))):
                continue
        rows[r["id"]] = dict(r, seen=prior.get("seen", stamp))
    counts, result = {}, []
    for row in sorted(rows.values(), key=lambda r: (r["date"], r["seen"], r["id"]), reverse=True):
        key = row["source"]
        counts[key] = counts.get(key, 0) + 1
        if counts[key] <= cap(BY_ID[key]):
            result.append(row)
    return result


def request(src):
    command = ["curl", "-q", "--fail", "--location", "--max-redirs", "4", "--proto", "=https",
               "--compressed", "--silent", "--show-error", "--connect-timeout", "9", "--max-time", "35",
               "--max-filesize", str(LIMIT), "-A", "AIAtlas/1.0 (+https://github.com/Sebastian-Bian/ai-research-observatory)",
               src["url"]]
    return subprocess.run(command, capture_output=True, check=True, timeout=40).stdout


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fetch_group(group, fetch):
    """One worker per host; arXiv calls are separated by at least 3.2 seconds."""
    results = {}
    for i, s in enumerate(group):
        if i:
            time.sleep(3.2 if s["format"] == "arxiv" else 1.0)
        k = s["id"]
        try:
            data = records(fetch(s), s, now()[:10])
        except (OSError, subprocess.SubprocessError, ValueError, ET.ParseError, KeyError, IndexError, TypeError, AttributeError) as exc:
            reason = type(exc).__name__
            if isinstance(exc, subprocess.CalledProcessError):
                reason = f"curl {exc.returncode}"
                match = re.search(rb"returned error: (\d+)", exc.stderr or b"")
                if match:
                    reason = "HTTP " + match[1].decode()
            print(f"{k} failed: {reason}", flush=True)
            results[k] = (None, dict(ok=False, checked=now(), count=0, error=reason))
        else:
            print(f"{k}: {len(data)}", flush=True)
            ts = now()
            results[k] = (data, dict(ok=True, checked=ts, success=ts, count=len(data), error=""))
    return results


def refresh(previous, selected, fetch=request):
    status = previous.get("status", {}).copy()
    results = {}
    pending = selected
    for attempt in range(2):
        groups = {}
        for s in pending:
            groups.setdefault(urlparse(s["url"]).hostname, []).append(s)
        with ThreadPoolExecutor(max_workers=6) as pool:
            jobs = [pool.submit(fetch_group, group, fetch) for group in sorted(groups.values(), key=len, reverse=True)]
            for job in as_completed(jobs):
                results.update(job.result())
        pending = [s for s in selected if not results[s["id"]][1]["ok"]]
        if not pending or attempt == 1:
            break
        time.sleep(4)
    fresh = []
    for src in selected:
        key = src["id"]
        rows, details = results[key]
        if rows is None:
            details["success"] = status.get(key, {}).get("success", "")
        else:
            fresh.extend(rows)
        status[key] = details
    stamp = now()
    return dict(updated=stamp, status=status, items=merge(previous.get("items", []), fresh, stamp))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", choices=list(BY_ID), help="只同步指定来源 ID")
    args = parser.parse_args()
    previous = json.loads(SNAPSHOT.read_text(encoding="utf-8")) if SNAPSHOT.exists() else {}
    selected = [s for s in SOURCES if not args.only or s["id"] in args.only]
    result = refresh(previous, selected)
    with NamedTemporaryFile(mode="w", dir=DATA, encoding="utf-8", delete=False) as tmp:
        json.dump(result, tmp, ensure_ascii=False, indent=1)
        tmp.write("\n")
    Path(tmp.name).replace(SNAPSHOT)
    print("Total:", len(result["items"]), flush=True)
    if not any(result["status"][s["id"]]["ok"] for s in selected):
        raise SystemExit("All selected sources failed; retained the previous items.")


if __name__ == "__main__":
    main()
