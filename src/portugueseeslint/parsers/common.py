"""Shared text utilities: sentence splitting, tokenization, syllables, and section classification."""

from __future__ import annotations

import math
import re

from portugueseeslint.models import Paragraph, Sentence
from portugueseeslint.source import LineIndex

# Abbreviations that never end a sentence.
_ABBREV_CI_RE = re.compile(
    r"(?<!\w)(?:p\.\s?ex|ex|e\.g|i\.e|et\s+al|al|vs|cf|ca|aprox|figs?|tabs?|eqs?|caps?|sec|seç|séc|refs?|vol|vols|pp|"
    r"orgs?|coords?|eds?|trad|arts?|inc|obs|op|cit|ibid|depto|univ|tel|av|a\.c|d\.c|núm|nº|máx|mín)\.$",
    re.IGNORECASE,
)
# Case-sensitive titles, so that "25 ms." still ends a sentence.
_ABBREV_CS_RE = re.compile(r"\b(?:Dr|Dra|Drs|Prof|Profa|Profs|Sr|Sra|Srta|Exmo|Exma|Me|Ma|St|Sto|Sta|Ltda|Cia|Jr|Id|Mr|Mrs)\.$")
# Abbreviations only when a number follows: "p. 12", "v. 3", "12 mar. 2018" (but "eles foram ao mar.")
_ABBREV_NUM_RE = re.compile(
    r"\b(?:p|v|n|f|fl|fls|s|t|no|jan|fev|mar|abr|maio|jun|jul|ago|set|out|nov|dez)\.$", re.IGNORECASE
)
_SINGLE_INITIAL_RE = re.compile(r"\b[A-ZÀ-Ý]\.$")
_LETTER = r"[^\W\d_]"
_WORD_RE = re.compile(rf"{_LETTER}+(?:['’-]{_LETTER}+)*|\d+(?:[.,]\d+)*")
_ALPHA_WORD_RE = re.compile(_LETTER)
_CITATION_MARKER_RE = re.compile(
    r"\\[A-Za-z]*(?:[cC]ite|apud)[A-Za-z]*\*?(?:\[[^\]]*\])*\{[^}]+\}|\[\d+(?:\s*[-,–]\s*\d+)*\]"
)
# Author-date citations as in ABNT NBR 10520: (SILVA; SOUZA, 2010, p. 3), Silva (2010), (IBGE, 2010)
_AUTHOR_DATE_RE = re.compile(
    r"\((?=[^()]*[A-ZÀ-Ý])[^()]{2,150}?,\s*(?:\[?(?:1[6-9]|20)\d{2}\]?[a-z]?|s\.\s?d\.|no prelo)(?![\d%])[^()]*\)"
    r"|(?<=[\w.])\s?\((?:1[6-9]|20)\d{2}[a-z]?(?:/\d{4})?(?:,\s*(?:p|v|cap|art)\.[^()]*)?\)"
)
_MATH_TOKEN = "MATHTOKEN"
_CITE_TOKEN = "CITETOKEN"


_SECTION_KINDS: tuple[tuple[str, str], ...] = (
    ("references", r"^(?:\d[\d.]*\s+)?(?:refer[êe]ncias?(?: bibliogr[áa]ficas?)?|bibliografia|references)$"),
    ("abstract", r"\bresumo\b|\babstract\b"),
    ("related_work", r"trabalhos (?:relacionados|correlatos|anteriores)|literatura|estado da arte|bibliogr[áa]fica"
                     r"|(?:referencial|fundamenta[çc][ãa]o|marco) te[óo]ric"),
    ("introduction", r"introdu[çc][ãa]o|motiva[çc][ãa]o|contextualiza[çc][ãa]o"),
    ("conclusion", r"conclus|considera[çc][õo]es finais|trabalhos futuros|s[íi]ntese final"),
    ("methodology", r"m[ée]todo|metodol|materia(?:l|is) e|procedimento|abordagem|arquitetura|implementa[çc]|projeto"
                    r"|sistema|algoritmo|modelo|percurso"),
    ("results", r"resultado|avalia[çc]|experimento|desempenho|achado"),
    ("discussion", r"discuss|limita[çc]|amea[çc]as|an[áa]lise"),
)  # fmt: skip


def classify_section_kind(title: str) -> str:
    title = title.lower().strip()
    return next((kind for kind, pattern in _SECTION_KINDS if re.search(pattern, title)), "body")


def tokenize_words(text: str) -> list[str]:
    """Extract readable words (excluding internal math/cite placeholders)."""
    return [t for t in _WORD_RE.findall(text) if t not in (_MATH_TOKEN, _CITE_TOKEN)]


# Words that appear in nearly every paragraph of one language and rarely in the others
_FUNCTION_WORDS = {
    "pt": frozenset("de do da dos das em um uma os ao à às é são não que com para por pelo pela se na nos nas e o ou".split()),
    "en": frozenset("the of and to is in that with this are was were by on from which we an be it at or not has have".split()),
    "es": frozenset("de el los las del y en una un es que con para por la se su sus lo como más e o".split()),
}


def is_foreign(words: list[str]) -> bool:
    """True for a passage in English or Spanish, such as the Abstract of a Brazilian thesis."""
    if len(words) < 8:
        return False
    lowered = [w.lower() for w in words]
    count = {lang: sum(w in known for w in lowered) for lang, known in _FUNCTION_WORDS.items()}
    other = max(count["en"], count["es"])
    return other >= 2 and other > count["pt"] * 1.4


_STRONG = "aeoáàâãéêóôõíú"


def count_syllables(word: str) -> int:
    """Count the syllables of a Portuguese word: one per vowel, minus the glides of its diphthongs."""
    w = re.sub(r"[^a-zà-ü]", "", word.lower())
    w = re.sub(r"qu(?=[aeiouáâãéêíóôõ])", "q", w)
    w = re.sub(r"gu(?=[aeiáâãéêí])", "g", w)
    accented = bool(re.search(r"[áâéêíóôúãõ]", w))
    count = 0
    for i, ch in enumerate(w):
        before, after = w[i - 1] if i else "", w[i + 1] if i + 1 < len(w) else ""
        if ch in _STRONG:
            # Second half of ão, ãe, õe
            if not (ch in "aeo" and before in ("ã", "õ")):
                count += 1
            # Unstressed final -ia, -io, -ua: his-tó-ria, but te-o-ri-a
            if ch in "aeo" and before and before in "iu" and accented and re.fullmatch(r"s?", w[i + 1 :]):
                count -= i >= 2 and w[i - 2] not in _STRONG + "iu"
        elif ch in "iuü":
            if before and before in _STRONG + "iu":
                # Falling diphthong (pai, causa, muito), except in a-in-da, ca-ir, ra-i-nha
                hiatus = after and after in "lmnrz" and (i + 2 >= len(w) or w[i + 2] not in _STRONG + "iu")
                count += bool(hiatus or (after == "n" and w[i + 2 : i + 3] == "h"))
            else:
                count += 1
        elif ch == "y":
            count += 1
    return max(1, count) if w else 0


def flesch_ease(sentences: list[Sentence]) -> float:
    """Flesch Reading Ease with the constants for Brazilian Portuguese (Martins et al., 1996).

    Higher is easier: 75-100 very easy, 50-75 easy, 25-50 difficult, below 25 very difficult.
    """
    words = [[w for w in s.words if _ALPHA_WORD_RE.search(w)] for s in sentences]
    words = [w for w in words if w]
    total = sum(len(w) for w in words)
    if not total:
        return 0.0
    syllables = sum(count_syllables(w) for sentence in words for w in sentence)
    return 248.835 - 1.015 * total / len(words) - 84.6 * syllables / total


def sentence_length_stats(sentences: list[Sentence]) -> tuple[float, float]:
    """Return (mean, std_dev) of sentence word counts."""
    lengths = [s.word_count for s in sentences if s.word_count > 0]
    if not lengths:
        return 0.0, 0.0
    mean = sum(lengths) / len(lengths)
    if len(lengths) < 2:
        return mean, 0.0
    variance = sum((x - mean) ** 2 for x in lengths) / len(lengths)
    return mean, math.sqrt(variance)


class MappedText:
    """Text whose every character remembers its offset in the original source."""

    __slots__ = ("text", "offs")

    def __init__(self, text: str = "", offs: list[int] | None = None) -> None:
        self.text = text
        self.offs = offs if offs is not None else []

    @classmethod
    def from_source(cls, source: str, start: int, end: int) -> MappedText:
        return cls(source[start:end], list(range(start, end)))

    def slice(self, start: int, end: int) -> MappedText:
        return MappedText(self.text[start:end], self.offs[start:end])

    def strip(self) -> MappedText:
        start = len(self.text) - len(self.text.lstrip())
        return self.slice(start, max(start, len(self.text.rstrip())))

    def sub(self, regex: re.Pattern, repl: str | int) -> MappedText:
        """Replace matches with a literal string, or with the capture group numbered ``repl``."""
        parts: list[str] = []
        offs: list[int] = []
        last = 0
        for m in regex.finditer(self.text):
            if m.end() == m.start():
                continue
            parts.append(self.text[last : m.start()])
            offs.extend(self.offs[last : m.start()])
            if isinstance(repl, int):
                a, b = m.span(repl)
                parts.append(self.text[a:b] if a >= 0 else "")
                offs.extend(self.offs[a:b] if a >= 0 else [])
            else:
                parts.append(repl)
                offs.extend([self.offs[m.start()]] * len(repl))
            last = m.end()
        parts.append(self.text[last:])
        offs.extend(self.offs[last:])
        return MappedText("".join(parts), offs)


_WS_RE = re.compile(r"\s+")
_CITE_RE = re.compile(_CITE_TOKEN)
_SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([.,;:!?])")
# A citation glued to the full stop ("... gains.\cite{x}") belongs to the sentence that just ended.
_TRAILING_RE = re.compile(r"(?:[\"')\]}’”]|" + _CITE_TOKEN + r")*")


def _drop_citations(mapped: MappedText) -> MappedText:
    return mapped.sub(_CITE_RE, "").sub(_WS_RE, " ").sub(_SPACE_BEFORE_PUNCT_RE, 1).strip()


def _sentence_boundaries(text: str) -> list[int]:
    boundaries: list[int] = []
    n = len(text)
    i = 0
    while i < n:
        ch = text[i]
        if ch not in ".!?":
            i += 1
            continue
        # Skip ellipsis "..."
        if ch == "." and i + 1 < n and text[i + 1] == ".":
            while i < n and text[i] == ".":
                i += 1
            continue
        j = _TRAILING_RE.match(text, i + 1).end()
        if j < n and not text[j].isspace():
            i += 1
            continue
        prefix = text[max(0, i - 15) : i + 1]
        follow = text[j:].lstrip()[:1]
        if ch == "." and (
            _ABBREV_CI_RE.search(prefix)
            or _ABBREV_CS_RE.search(prefix)
            or _SINGLE_INITIAL_RE.search(prefix)
            or (follow.isdigit() and _ABBREV_NUM_RE.search(prefix))
            or re.match(r"\s*ex\.", text[j:]) and prefix.endswith("p.")
            or (follow.islower() and prefix.lower().endswith("etc."))
        ):
            i += 1
            continue
        boundaries.append(j)
        i = j
    if not boundaries or boundaries[-1] < n:
        boundaries.append(n)
    return boundaries


def build_paragraph(
    mapped: MappedText,
    source: str,
    lines: LineIndex,
    section_title: str,
    kind: str = "prose",
) -> Paragraph | None:
    """Split mapped prose into Sentence objects with exact source positions."""
    mapped = mapped.sub(_WS_RE, " ").strip()
    if not mapped.text or classify_section_kind(section_title) == "references" or is_foreign(tokenize_words(mapped.text)):
        return None
    mapped = mapped.sub(_AUTHOR_DATE_RE, _CITE_TOKEN)

    sentences: list[Sentence] = []
    start = 0
    for end in _sentence_boundaries(mapped.text):
        segment = mapped.slice(start, end).strip()
        start = end
        has_citation = _CITE_TOKEN in segment.text or bool(_CITATION_MARKER_RE.search(segment.text))
        clean = _drop_citations(segment)
        words = tokenize_words(clean.text)
        if not words:
            if has_citation and sentences:
                sentences[-1].has_citation = True
            continue
        first, last = clean.offs[0], max(clean.offs)
        sentences.append(
            Sentence(
                text=clean.text,
                raw_text=source[first : last + 1],
                line=lines.line_at(first),
                end_line=lines.line_at(last),
                words=words,
                section=section_title,
                has_citation=has_citation,
                kind=kind,
                offsets=clean.offs,
            )
        )

    if not sentences:
        return None
    return Paragraph(
        text=_drop_citations(mapped).text,
        raw_text=source[mapped.offs[0] : max(mapped.offs) + 1],
        line=sentences[0].line,
        end_line=sentences[-1].end_line,
        sentences=sentences,
        section=section_title,
        kind=kind,
    )
