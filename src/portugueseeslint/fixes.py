"""Automatic fixes, limited to replacements that keep both meaning and grammar."""

from __future__ import annotations

import difflib
import re

from portugueseeslint.models import Fix, Issue, LintReport, Sentence
from portugueseeslint.source import SourceFile, write_source

# (padrão da expressão inteira, substituição). Cada troca vale em qualquer contexto em que a expressão aparece.
_SAFE: tuple[tuple[re.Pattern, str], ...] = tuple(
    (re.compile(pattern), replacement)
    for pattern, replacement in (
        (r"(?:devido ao|pelo|em (?:virtude|razão|função|decorrência) do) fato de que", "porque"),
        (r"no (?:presente|exato) momento", "agora"),
        (r"supracitad([oa]s?)", r"citad\1"),
        (r"outrossim", "também"),
        (r"destarte|dessarte", "assim"),
        (r"mormente", "principalmente"),
        (r"pra", "para"),
        (r"tá", "está"),
        (r"elucid(ar|ando|ad[oa]s?|a|am|ou|aram|amos|ará|arão)", r"esclarec\1"),
    )
)
# "com o intuito de avaliar" -> "para avaliar", só antes de um infinitivo
_PURPOSE_RE = re.compile(r"(?:com o|no) (?:intuito|propósito) de|com a finalidade de")
_INFINITIVE_RE = re.compile(r" [^\W\d_]+[aei]r\b")
# "realizamos a análise dos dados" -> "analisamos os dados". Só verbos regulares em -ar, que mantêm a terminação
_NOMINAL_RE = re.compile(
    r"(?:realiz|efetu)(ar|ando|a|am|amos|ou|aram|ará|arão) (?:a |uma |o |um )?(\w+) d([oa]s?)"
)
# "vamos estar analisando" -> "vamos analisar": o gerúndio vira infinitivo trocando só a terminação
_GERUND_RE = re.compile(
    r"((?:vou|vai|vamos|vão|irá|irão|iremos|poderá|poderão|deverá|deverão) )estar (\w+[aei])ndo"
)
_REGULAR_STEMS = {
    "análise": "analis", "avaliação": "avali", "comparação": "compar", "coleta": "colet", "validação": "valid",
    "identificação": "identific", "implementação": "implement", "verificação": "verific", "seleção": "selecion",
    "classificação": "classific", "otimização": "otimiz", "investigação": "investig", "simulação": "simul",
    "quantificação": "quantific", "codificação": "codific",
}  # fmt: skip

_REMOVABLE_RE = re.compile(
    r"(?:(?:vale|cabe|convém|cumpre|importa) |é (?:importante|interessante|válido|necessário|relevante|fundamental) "
    r"|deve-se )(?:ressaltar|destacar|salientar|frisar|enfatizar|mencionar|lembrar|notar|observar) que"
    r"|(?:ressalta|destaca|salienta|frisa|enfatiza)-se que"
)


def _replacement(key: str, rest: str) -> str | None:
    for pattern, replacement in _SAFE:
        if m := pattern.fullmatch(key):
            text = m.expand(replacement)
            # esclarecer é da segunda conjugação
            return _to_second_conjugation(text) if text.startswith("esclarec") else text
    if _PURPOSE_RE.fullmatch(key) and _INFINITIVE_RE.match(rest):
        return "para"
    if m := _GERUND_RE.fullmatch(key):
        return f"{m.group(1)}{m.group(2)}r"
    if (m := _NOMINAL_RE.fullmatch(key)) and m.group(2) in _REGULAR_STEMS:
        return f"{_REGULAR_STEMS[m.group(2)]}{m.group(1)} {m.group(3)}"
    return None


def _to_second_conjugation(word: str) -> str:
    endings = {"ar": "er", "ando": "endo", "a": "e", "am": "em", "ou": "eu", "aram": "eram", "amos": "emos",
               "ará": "erá", "arão": "erão", "ado": "ido", "ada": "ida", "ados": "idos", "adas": "idas"}  # fmt: skip
    stem = "esclarec"
    return stem + endings[word[len(stem) :]]


def inside_quotes(text: str, position: int) -> bool:
    return text.count('"', 0, position) % 2 == 1 or text.count("“", 0, position) > text.count("”", 0, position)


def suggest_fix(sentence: Sentence, start: int, end: int, source: str) -> Fix | None:
    """Build a fix for ``sentence.text[start:end]``, or None when no safe one exists."""
    matched = sentence.text[start:end]
    key = " ".join(matched.lower().replace("’", "'").split())
    if not sentence.offsets or inside_quotes(sentence.text, start):
        return None
    src_start, src_end = sentence.offsets[start], sentence.offsets[end - 1] + 1
    # Markup or comments inside the phrase would be lost, so require a literal match in the source.
    if " ".join(source[src_start:src_end].split()) != " ".join(matched.split()):
        return None

    if _REMOVABLE_RE.fullmatch(key):
        follow = end + 1
        if start != 0 or follow >= len(sentence.text) or not sentence.text[follow].isalpha():
            return None
        next_offset = sentence.offsets[follow]
        gap = source[src_end:next_offset]
        if gap.strip() or source[next_offset] != sentence.text[follow]:
            return None
        return Fix(src_start, next_offset, "", capitalize_next=True)

    replacement = _replacement(key, sentence.text[end:])
    if replacement is None:
        return None
    if matched[0].isupper():
        replacement = replacement[0].upper() + replacement[1:]
    return Fix(src_start, src_end, replacement)


def _apply(text: str, fixes: list[Fix]) -> tuple[str, int]:
    applied = 0
    limit = len(text) + 1
    for fix in sorted(fixes, key=lambda f: (f.start, f.end), reverse=True):
        if fix.end > limit:
            continue  # overlaps a fix that was already applied
        text = text[: fix.start] + fix.replacement + text[fix.end :]
        if fix.capitalize_next:
            at = fix.start + len(fix.replacement)
            text = text[:at] + text[at : at + 1].upper() + text[at + 1 :]
        limit = fix.start
        applied += 1
    return text, applied


def fix_reports(reports: list[LintReport], dry_run: bool = False) -> tuple[int, str, list[str]]:
    """Apply every available fix. Returns (number applied, unified diff, warnings)."""
    pending: dict[str, tuple[SourceFile, dict[tuple[int, int], Fix]]] = {}
    for report in reports:
        sources = {f.path: f for f in report.files}
        for issue in report.issues:
            source = sources.get(issue.path or report.path)
            if issue.fix is not None and source is not None:
                fixes = pending.setdefault(source.path, (source, {}))[1]
                fixes[(issue.fix.start, issue.fix.end)] = issue.fix

    total = 0
    diffs: list[str] = []
    warnings: list[str] = []
    for path, (source, fixes) in sorted(pending.items()):
        if not source.writable:
            warnings.append(f"{path}: quebras de linha misturadas; arquivo não corrigido")
            continue
        new_text, applied = _apply(source.text, list(fixes.values()))
        total += applied
        diffs.extend(
            line if line.endswith("\n") else line + "\n"
            for line in difflib.unified_diff(
                source.text.splitlines(keepends=True), new_text.splitlines(keepends=True), path, path
            )
        )
        if not dry_run:
            write_source(source, new_text)
    return total, "".join(diffs), warnings


def fixable_count(issues: list[Issue]) -> int:
    return sum(1 for issue in issues if issue.fix is not None)
