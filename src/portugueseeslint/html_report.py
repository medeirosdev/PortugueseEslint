"""Self-contained HTML report: the readable text with every issue marked, for supervisors and co-authors."""

from __future__ import annotations

from collections import defaultdict
from html import escape

from portugueseeslint.models import Issue, LintReport, Paragraph, Sentence, Severity

_CSS = """
:root{--bg:#f7f7f5;--card:#fff;--ink:#1d2126;--soft:#5d6670;--line:#dfe2e5;--ai:#a3265c;--ai-bg:#fbe3ed;
--cl:#1f5fa8;--cl-bg:#e1edfa;--ok:#1c7a4a;--bad:#b3261e;color-scheme:light dark}
@media(prefers-color-scheme:dark){:root{--bg:#15181c;--card:#1d2126;--ink:#e6e8ea;--soft:#9aa3ad;--line:#333a42;
--ai:#f28ab5;--ai-bg:#4a2035;--cl:#8bbcf2;--cl-bg:#1f3a57;--ok:#6ccf9b;--bad:#ff8a80}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,sans-serif}
main{max-width:1080px;margin:0 auto;padding:32px 20px 80px}h1{font-size:1.5rem;margin:28px 0 0;overflow-wrap:anywhere}
h2{font-size:1.15rem;margin:40px 0 12px}h3{font-size:1.05rem;margin:32px 0 8px}.soft{color:var(--soft)}
.scores{display:flex;flex-wrap:wrap;gap:16px;margin:20px 0}
.score{flex:1 1 240px;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px 20px}
.score b{font-size:2rem;font-variant-numeric:tabular-nums}.ok{color:var(--ok)}.bad{color:var(--bad)}
.wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.92rem}
th,td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:right;font-variant-numeric:tabular-nums}
th:first-child,td:first-child{text-align:left}th{color:var(--soft);font-weight:600}
.filters{position:sticky;top:0;background:var(--bg);padding:12px 0;display:flex;flex-wrap:wrap;gap:20px;z-index:1;
border-bottom:1px solid var(--line)}label{cursor:pointer}
.row{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:28px;padding:10px 0}
.text{font-family:Georgia,'Times New Roman',serif;font-size:1.06rem;margin:0}.kind{font-size:.8rem;color:var(--soft)}
.list{padding-left:18px;border-left:3px solid var(--line)}
.notes{list-style:none;margin:0;padding:0;font-size:.86rem;line-height:1.45}
.notes li{border-left:3px solid var(--cl);padding:2px 0 2px 10px;margin-bottom:10px}.notes li.ai{border-color:var(--ai)}
.notes code{font-size:.8rem;color:var(--soft)}
mark{color:inherit;background:var(--cl-bg);border-bottom:2px solid var(--cl);border-radius:2px;padding:0 1px}
mark.ai{background:var(--ai-bg);border-color:var(--ai)}u{text-decoration:underline dotted var(--cl) 2px;
text-underline-offset:4px}u.ai{text-decoration-color:var(--ai)}sup{font:600 .68rem system-ui;margin-left:3px}
.hide-ai .notes .ai,.hide-clarity .notes .clarity{display:none}
.hide-ai mark.ai,.hide-clarity mark.clarity{background:none;border:0}
.hide-ai u.ai,.hide-clarity u.clarity{text-decoration:none}
.hide-ai sup.ai,.hide-clarity sup.clarity{display:none}
@media(max-width:800px){.row{grid-template-columns:minmax(0,1fr);gap:8px}}
@media print{.filters{display:none}.row{break-inside:avoid}}
"""
_KINDS = {"footnote": "Nota de rodapé", "caption": "Legenda"}
_JS = """
document.querySelectorAll('.filters input').forEach(box=>box.addEventListener('change',()=>
document.body.classList.toggle('hide-'+box.value,!box.checked)));
"""


def _count(number: int, one: str, many: str) -> str:
    return f"{number} {one if number == 1 else many}"


def _note(number: int, issue: Issue) -> str:
    fix = f"<br><span class='soft'>{escape(issue.suggestion)}</span>" if issue.suggestion else ""
    severity = "Erro: " if issue.severity is Severity.ERROR else ""
    where = f"{issue.path.rsplit('/', 1)[-1]}:{issue.line}" if issue.path else f"linha {issue.line}"
    return (
        f"<li class='{issue.group}'><b>{number}.</b> {severity}{escape(issue.message.replace('MATHTOKEN', '[fórmula]'))}{fix}"
        f"<br><code>{issue.rule_id} · {escape(where)}</code></li>"
    )


def _sentence(sentence: Sentence, issues: list[tuple[int, Issue]]) -> str:
    """Mark matched words, and underline the sentence when an issue concerns all of it."""
    text = sentence.text
    marks: list[tuple[int, int, int, str]] = []
    whole: list[tuple[int, Issue]] = []
    for number, issue in issues:
        start = sentence.offsets.index(issue.doc_offset) if issue.match and issue.doc_offset in sentence.offsets else -1
        end = start + len(issue.match)
        if start >= 0 and text[start:end] == issue.match and all(end <= a or start >= b for a, b, _, _ in marks):
            marks.append((start, end, number, issue.group))
        else:
            whole.append((number, issue))
    parts: list[str] = []
    last = 0
    for start, end, number, group in sorted(marks):
        parts.append(escape(text[last:start]))
        parts.append(f"<mark class='{group}'>{escape(text[start:end])}</mark><sup class='{group}'>{number}</sup>")
        last = end
    parts.append(escape(text[last:]))
    html = "".join(parts).replace("MATHTOKEN", "<i>[fórmula]</i>")
    if whole:
        group = "ai" if any(i.group == "ai" for _, i in whole) else "clarity"
        refs = "".join(f"<sup class='{i.group}'>{n}</sup>" for n, i in whole)
        html = f"<u class='{group}'>{html}</u>{refs}"
    return html


def _paragraph(para: Paragraph, by_sentence: dict[int, list[tuple[int, Issue]]]) -> str:
    text = " ".join(_sentence(s, by_sentence.get(id(s), [])) for s in para.sentences)
    notes = "".join(_note(n, i) for s in para.sentences for n, i in by_sentence.get(id(s), []))
    label = f"<div class='kind'>{_KINDS[para.kind]}</div>" if para.kind in ("footnote", "caption") else ""
    return (
        f"<div class='row'><div class='{para.kind}'>{label}<p class='text'>{text}</p></div>"
        f"<ul class='notes'>{notes}</ul></div>"
    )


def _report(report: LintReport) -> str:
    doc = report.document
    sentences = doc.sentences if doc else []
    by_sentence: dict[int, list[tuple[int, Issue]]] = defaultdict(list)
    by_section: dict[str, list[tuple[int, Issue]]] = defaultdict(list)
    spans = [(s.offsets[0], max(s.offsets), s) for s in sentences if s.offsets]
    titles = {s.title for s in doc.sections} if doc else set()
    for issue in report.issues:
        home = None
        if issue.doc_offset is not None:
            home = next((s for a, b, s in spans if a <= issue.doc_offset <= b), None)
        if home is not None:
            by_sentence[id(home)].append((0, issue))
        else:
            by_section[issue.section if issue.section in titles else ""].append((0, issue))

    # Number the notes in reading order: marked words first, then notes about the whole sentence
    number = 0

    def renumber(notes: list[tuple[int, Issue]]) -> None:
        nonlocal number
        notes.sort(key=lambda n: (not n[1].match, n[1].doc_offset or 0))
        for i, (_, issue) in enumerate(notes):
            number += 1
            notes[i] = (number, issue)

    renumber(by_section[""])
    done = set()
    for section in doc.sections if doc else ():
        if section.title not in done:
            done.add(section.title)
            renumber(by_section[section.title])
        for sentence in section.sentences:
            if id(sentence) in by_sentence:
                renumber(by_sentence[id(sentence)])

    def score(name: str, value: int, minimum: int, meaning: str) -> str:
        state = "ok" if value >= minimum else "bad"
        return (
            f"<div class='score'>{name}<br><b class='{state}'>{value}</b><span class='soft'> / 100, mínimo {minimum}"
            f"</span><br><span class='soft'>{meaning}</span></div>"
        )

    rows = "".join(
        f"<tr><td>{escape(s.title)}</td><td>{s.word_count}</td><td>{s.avg_sentence_length:.1f}</td>"
        f"<td>{s.flesch:.0f}</td><td>{s.issue_count}</td></tr>"
        for s in report.section_stats
    )
    verdict = "<span class='ok'>Aprovado</span>" if report.passed else "<span class='bad'>Precisa de revisão</span>"
    counts = ", ".join(
        (
            _count(report.error_count, "erro", "erros"),
            _count(report.warning_count, "aviso", "avisos"),
            _count(report.info_count, "nota", "notas"),
        )
    )
    out = [
        f"<h1>{escape(report.path)}</h1><p class='soft'>{verdict} · {report.word_count} palavras · "
        f"{counts} · "
        f"perfil {escape(report.profile)}</p><div class='scores'>",
        score("Padrões de IA", report.ai_score, report.ai_threshold, "100 significa que nenhum padrão típico de IA foi encontrado."),
        score("Clareza", report.clarity_score, report.clarity_threshold, "100 significa que nada atrapalha a leitura."),
        "</div>",
        "".join(f"<p class='bad'>{escape(w)}</p>" for w in report.warnings),
        "<div class='wrap'><table><tr><th>Seção</th><th>Palavras</th><th>Palavras por frase</th><th>Facilidade de leitura</th>"
        f"<th>Problemas</th></tr>{rows}</table></div>",
    ]
    if loose := by_section.pop("", []):
        out.append(f"<h2>Documento inteiro</h2><ul class='notes'>{''.join(_note(n, i) for n, i in loose)}</ul>")
    if doc:
        out.append("<h2>Texto</h2>")
        for section in doc.sections:
            if section.paragraphs:
                out.append(f"<h3>{escape(section.title)}</h3>")
                if notes := by_section.pop(section.title, []):
                    out.append(f"<ul class='notes'>{''.join(_note(n, i) for n, i in notes)}</ul>")
                out.extend(_paragraph(p, by_sentence) for p in section.paragraphs)
        for title, notes in by_section.items():
            if not notes:
                continue
            out.append(f"<h3>{escape(title)}</h3><ul class='notes'>{''.join(_note(n, i) for n, i in notes)}</ul>")
    return "".join(out)


def format_html(reports: list[LintReport]) -> str:
    body = "<hr>".join(_report(r) for r in reports)
    return (
        "<!DOCTYPE html>\n<html lang='pt-BR'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>Relatório do PortugueseEslint</title><style>{_CSS}</style></head><body><main>"
        "<div class='filters'><span class='soft'>Mostrar:</span>"
        "<label><input type='checkbox' value='ai' checked> Padrões de IA</label>"
        f"<label><input type='checkbox' value='clarity' checked> Clareza</label></div>{body}"
        "<p class='soft'>Padrões de IA são expressões que essas ferramentas repetem demais. Eles não provam quem escreveu o texto.</p>"
        f"</main><script>{_JS}</script></body></html>\n"
    )
