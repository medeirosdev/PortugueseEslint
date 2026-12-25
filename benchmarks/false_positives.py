#!/usr/bin/env python3
"""Measure how often each rule fires on papers written before LLM writing tools existed.

    python benchmarks/false_positives.py download   # a few minutes, with a pause between requests
    python benchmarks/false_positives.py measure    # seconds

Only the addresses are stored in the repository. The papers belong to their authors and stay in the cache.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import sys
import time
import urllib.request
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))

from portugueseeslint.config import get_profile  # noqa: E402
from portugueseeslint.engine import lint_file  # noqa: E402
from portugueseeslint.parsers.common import flesch_ease, sentence_length_stats  # noqa: E402
from portugueseeslint.rules import ALL_RULES  # noqa: E402

MIN_CLARITY = get_profile("academic-clear").min_clarity_score
CORPUS = HERE / "human_corpus.json"
API = "https://articlemeta.scielo.org/api/v1/article/identifiers/"


_MEASURES = (
    "Words per sentence",
    "Commas per sentence",
    "'Que' per sentence",
    "Words per paragraph",
    "Sentences per paragraph",
    "Flesch reading ease per section",
    "Sentence length deviation per section",
)


def _get(url: str) -> tuple[str, bytes]:
    request = urllib.request.Request(url, headers={"User-Agent": "portuguese-lint-benchmark/1.0"})
    for pause in (5, 15, 0):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.url, response.read()
        except OSError:
            if not pause:
                raise
            time.sleep(pause)  # the site is busy
    raise AssertionError


# Quotations are other people's words, and tables and formulas are not prose
_SKIP_TAGS = {"table-wrap", "fig", "fig-group", "disp-formula", "disp-quote", "fn", "fn-group", "supplementary-material"}


def _inline(node: ElementTree.Element) -> str:
    if node.tag in _SKIP_TAGS:
        text = ""
    elif node.tag == "inline-formula":
        text = "$x$"
    else:
        text = (node.text or "") + "".join(_inline(child) for child in node)
        if node.tag == "xref" and node.get("ref-type") == "bibr" and re.fullmatch(r"[\d\s,;–-]+", text):
            text = f" [{text.strip().split(',')[0].split(';')[0]}]"
        elif node.tag == "sup":
            text = text if text.startswith(" [") else ""
    return text + (node.tail or "")


def _paragraph(node: ElementTree.Element) -> str:
    tail, node.tail = node.tail, None
    text = " ".join(_inline(node).split())
    node.tail = tail
    return re.sub(r"^([#>*+-]|\d+[.)])(?=\s)", r"\\\1", text)


def _sections(node: ElementTree.Element, level: int) -> list[str]:
    blocks: list[str] = []
    for child in node:
        if child.tag == "title":
            blocks.append("#" * min(level, 6) + " " + _paragraph(child))
        elif child.tag == "sec":
            blocks.extend(_sections(child, level + 1))
        elif child.tag == "p":
            blocks.append(_paragraph(child))
        elif child.tag == "list":
            blocks.append("\n".join("- " + _paragraph(p) for p in child.iter("p")))
    return [b for b in blocks if b.strip("# ")]


def to_markdown(xml: bytes) -> str | None:
    """Convert a SciELO article to Markdown, or return None when it is not a full article in Portuguese."""
    root = ElementTree.fromstring(xml)
    body = root.find("body")
    if root.get("{http://www.w3.org/XML/1998/namespace}lang") != "pt" or body is None:
        return None
    blocks = _sections(body, 1)
    if sum(len(b.split()) for b in blocks) < 1500:
        return None
    abstract = root.find("front/article-meta/abstract")
    if abstract is not None:
        body_title = [] if blocks[0].startswith("#") else ["## Texto"]
        blocks = ["## Resumo", " ".join(_paragraph(p) for p in abstract.iter("p")), *body_title, *blocks]
    return "\n\n".join(blocks) + "\n"


def select(cache: Path, size: int) -> None:
    """Choose the corpus: published in 2017 or 2018, written in Portuguese, at most two articles per journal."""
    found: dict[str, dict] = {}
    for month in range(1, 13):
        url = f"{API}?collection=scl&from=2018-{month:02d}-01&until=2018-{month:02d}-12&limit=1000"
        for item in json.loads(_get(url)[1])["objects"]:
            if item["code"][10:14] in ("2017", "2018"):
                found[item["code"]] = item
    order = sorted(found, key=lambda pid: hashlib.sha256(pid.encode()).hexdigest())
    # At most two articles per journal, plus spares for those that turn out to be in English or too short
    per_journal: Counter = Counter()
    queue = []
    for pid in order:
        per_journal[pid[1:10]] += 1
        if per_journal[pid[1:10]] <= 6:
            queue.append(pid)

    def in_portuguese(pid: str) -> bool:
        try:
            head = _get(f"{API.replace('identifiers/', '')}?collection=scl&code={pid}&format=xmlrsps")[1][:600]
        except OSError:
            return False
        return b'xml:lang="pt"' in head and b'article-type="research-article"' in head

    def fetch(pid: str) -> tuple[str, str, str | None]:
        try:
            page = _get(f"https://www.scielo.br/scielo.php?script=sci_arttext&pid={pid}&lng=pt")[0].split("?")[0]
            return pid, page, to_markdown(_get(f"{page}?format=xml&lang=pt")[1])
        except (OSError, ElementTree.ParseError):
            return pid, "", None

    cache.mkdir(parents=True, exist_ok=True)
    papers: list[dict] = []
    chosen: Counter = Counter()
    with ThreadPoolExecutor(4) as api, ThreadPoolExecutor(2) as site:
        for start in range(0, len(queue), 24):
            batch = queue[start : start + 24]
            batch = [pid for pid, ok in zip(batch, api.map(in_portuguese, batch)) if ok and chosen[pid[1:10]] < 2]
            for pid, page, text in site.map(fetch, batch):
                if text is None or chosen[pid[1:10]] >= 2 or len(papers) == size:
                    continue
                chosen[pid[1:10]] += 1
                papers.append({"id": pid, "url": page, "split": "test" if len(papers) % 2 else "tune"})
                (cache / f"{pid}.md").write_text(text, encoding="utf-8")
                payload = {"source": "SciELO Brazil, 2017-2018", "papers": papers}
                CORPUS.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
            print(len(papers), "articles", flush=True)
            if len(papers) == size:
                return


def download(cache: Path) -> None:
    cache.mkdir(parents=True, exist_ok=True)
    for paper in json.loads(CORPUS.read_text(encoding="utf-8"))["papers"]:
        target = cache / f"{paper['id']}.md"
        if target.exists():
            continue
        try:
            text = to_markdown(_get(f"{paper['url']}?format=xml&lang=pt")[1])
        except (OSError, ElementTree.ParseError) as exc:
            print(f"{paper['id']}: {exc}", flush=True)
            continue
        if text:
            target.write_text(text, encoding="utf-8")


def _percentiles(job: tuple[str, str]) -> dict[str, list[float]]:
    report = lint_file(job[1])
    values: dict[str, list[float]] = {name: [] for name in _MEASURES}
    for section in report.document.sections:
        prose = [s for s in section.sentences if s.kind == "prose"]
        values["Words per sentence"].extend(s.word_count for s in prose)
        values["Commas per sentence"].extend(s.text.count(",") for s in prose)
        values["'Que' per sentence"].extend(len(re.findall(r"\bque\b", s.text, re.I)) for s in prose)
        if len(prose) >= 3 and sum(s.word_count for s in prose) >= 35:
            values["Flesch reading ease per section"].append(flesch_ease(prose))
        if len(prose) >= 5:
            values["Sentence length deviation per section"].append(sentence_length_stats(prose)[1])
        if section.kind != "abstract":
            paragraphs = [p for p in section.paragraphs if p.kind == "prose"]
            values["Words per paragraph"].extend(p.word_count for p in paragraphs)
            values["Sentences per paragraph"].extend(len(p.sentences) for p in paragraphs)
    return {k: sorted(v) for k, v in values.items()}


def percentiles(cache: Path, split: str) -> None:
    """Print the median across papers of each paper's own percentiles, so that long papers do not dominate."""
    papers = json.loads(CORPUS.read_text(encoding="utf-8"))["papers"]
    jobs = [(p["id"], str(cache / f"{p['id']}.md")) for p in papers if split in ("all", p["split"])]
    jobs = [job for job in jobs if Path(job[1]).exists()]
    with ProcessPoolExecutor() as pool:
        results = list(pool.map(_percentiles, jobs))
    points = (10, 50, 90, 95, 98)
    print("| Measure | " + " | ".join(f"p{p}" for p in points) + " |\n| --- |" + " ---: |" * len(points))
    for name in _MEASURES:
        cells = []
        for p in points:
            each = [r[name][min(len(r[name]) - 1, len(r[name]) * p // 100)] for r in results if r[name]]
            cells.append(f"{statistics.median(each):.3g}")
        print(f"| {name} | " + " | ".join(cells) + " |")


def _lint(job: tuple[str, str]) -> tuple[str, dict]:
    paper_id, main = job
    report = lint_file(main)
    return paper_id, {
        "words": report.word_count,
        "ai": report.ai_score,
        "clarity": report.clarity_score,
        "ai_gate": report.ai_score >= report.ai_threshold
        and not any(i.group == "ai" and i.severity.value == "error" for i in report.issues),
        "passed": report.passed,
        "strict": lint_file(main, config=get_profile("academic-strict")).passed,
        "rules": dict(Counter(i.rule_id for i in report.issues)),
        "matches": [(i.rule_id, i.match.lower() or i.message, i.excerpt) for i in report.issues],
    }


def measure(cache: Path, split: str, examples: str | None) -> None:
    papers = json.loads(CORPUS.read_text(encoding="utf-8"))["papers"]
    jobs = [(p["id"], str(cache / f"{p['id']}.md")) for p in papers if split in ("all", p["split"])]
    jobs = [job for job in jobs if Path(job[1]).exists()]
    with ProcessPoolExecutor() as pool:
        results = dict(pool.map(_lint, jobs))
    if not results:
        sys.exit("No papers in the cache. Run the download step first.")

    if examples:
        phrases = Counter((m[1]) for r in results.values() for m in r["matches"] if m[0] == examples)
        for phrase, count in phrases.most_common(40):
            sample = next(m[2] for r in results.values() for m in r["matches"] if m[:2] == (examples, phrase))
            print(f"{count:5d}  {phrase}  |  {sample}")
        return

    total = len(results)
    words = sum(r["words"] for r in results.values())
    ai, clarity = (sorted(r[k] for r in results.values()) for k in ("ai", "clarity"))
    print(f"Papers: {total} of {len(jobs)}, {words:,} words\n")
    print(f"- Median scores: AI patterns {ai[total // 2]}, clarity {clarity[total // 2]}")
    print(f"- Pass the AI-pattern gate: {sum(r['ai_gate'] for r in results.values())} of {total}")
    print(f"- Reach the clarity minimum: {sum(c >= MIN_CLARITY for c in clarity)} of {total}")
    print(f"- Pass everything with academic-clear: {sum(r['passed'] for r in results.values())} of {total}")
    print(f"- Pass everything with academic-strict: {sum(r['strict'] for r in results.values())} of {total}\n")
    print("| Rule | Name | Score | Papers flagged | Issues per 1,000 words |")
    print("| --- | --- | --- | ---: | ---: |")
    rows = []
    for rule in ALL_RULES:
        flagged = sum(1 for r in results.values() if rule.meta.id in r["rules"])
        count = sum(r["rules"].get(rule.meta.id, 0) for r in results.values())
        rows.append((flagged, count, rule.meta))
    for flagged, count, meta in sorted(rows, key=lambda r: (-r[0], -r[1], r[2].id)):
        if meta.id in ("CB001", "CG001"):
            continue  # need project configuration or source code
        rate = f"{100 * flagged / total:.0f}%"
        group = "AI" if meta.ai_pattern else "clarity"
        print(f"| `{meta.id}` | {meta.name} | {group} | {rate} | {1000 * count / words:.2f} |")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("select", "download", "measure", "percentiles"))
    parser.add_argument("--cache", type=Path, default=HERE / ".cache")
    parser.add_argument("--split", choices=("tune", "test", "all"), default="test")
    parser.add_argument("--examples", metavar="RULE", help="List what a rule matched instead of the table.")
    args = parser.parse_args()
    if args.command == "select":
        select(args.cache, 80)
    elif args.command == "download":
        download(args.cache)
    elif args.command == "percentiles":
        percentiles(args.cache, args.split)
    else:
        measure(args.cache, args.split, args.examples)


if __name__ == "__main__":
    main()
