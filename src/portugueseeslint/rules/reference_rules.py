"""Objective LaTeX checks: undefined references, uncited floats, missing bibliography keys, acronyms."""

from __future__ import annotations

import difflib
import re

from portugueseeslint.config import LintConfig
from portugueseeslint.lexicons.acronyms import COMMON_ACRONYMS
from portugueseeslint.models import CodeInventory, Document, Issue, RuleMeta, Severity
from portugueseeslint.rules.base import BaseRule, make_excerpt


def _closest(key: str, known: list[str]) -> str:
    match = difflib.get_close_matches(key, known, n=1, cutoff=0.75)
    return f" Seria '{match[0]}'?" if match else ""


class UndefinedReferenceRule(BaseRule):
    meta = RuleMeta(
        id="LX005",
        name="undefined-reference",
        category="latex",
        default_severity=Severity.ERROR,
        description="Aponta \\ref (e similares) sem o \\label correspondente.",
        why="No PDF, a referência sem destino aparece como '??'.",
        example_bad="Figura~\\ref{fig:latencia} quando só existe \\label{fig:lat}.",
        example_good="Figura~\\ref{fig:lat}",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        refs = doc.references
        if refs is None or refs.external:
            return []
        return [
            Issue(
                rule_id=self.meta.id,
                severity=severity,
                line=1,
                offset=offset,
                match=key,
                message=f'Referência a um rótulo que não existe: "{key}"',
                suggestion="Crie o \\label ou corrija o nome." + _closest(key, list(refs.labels)),
            )
            for key, offset in refs.references
            if key not in refs.labels
        ]


class UncitedFloatRule(BaseRule):
    meta = RuleMeta(
        id="LX006",
        name="uncited-float",
        category="latex",
        default_severity=Severity.WARNING,
        description="Aponta figuras, tabelas e quadros com rótulo que o texto nunca menciona.",
        why="O leitor precisa saber quando olhar cada figura, e a ABNT pede a menção no texto.",
        example_bad="Uma figura com \\label{fig:ambiente} e nenhum \\ref{fig:ambiente}.",
        example_good="A Figura~\\ref{fig:ambiente} mostra o ambiente de teste.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        refs = doc.references
        if refs is None:
            return []
        used = {key for key, _ in refs.references}
        issues: list[Issue] = []
        for item in refs.floats:
            if used.isdisjoint(item.labels):
                kind = {"quadro": "Quadro", "grafico": "Gráfico"}.get(item.env, "Tabela" if "table" in item.env else "Figura")
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=1,
                        offset=item.offset,
                        match=item.labels[0],
                        message=f'{kind} sem menção no texto: "{item.labels[0]}"',
                        suggestion=f"Mencione com \\ref{{{item.labels[0]}}} onde ajuda o argumento, ou retire.",
                    )
                )
        return issues


class MissingBibEntryRule(BaseRule):
    meta = RuleMeta(
        id="LX007",
        name="missing-bib-entry",
        category="latex",
        default_severity=Severity.ERROR,
        description="Aponta chaves de \\cite que não estão na bibliografia.",
        why="No PDF, a chave ausente aparece como '?'. Em textos feitos com IA, ela costuma indicar uma fonte inventada.",
        example_bad="\\cite{silva2023rapido} sem essa entrada no .bib.",
        example_good="\\cite{silva2023} com a entrada @article{silva2023, ...}.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        refs = doc.references
        if refs is None or refs.bibliography is None:
            return []
        known = sorted(refs.bibliography)
        return [
            Issue(
                rule_id=self.meta.id,
                severity=severity,
                line=1,
                offset=offset,
                match=key,
                message=f'Citação que não está na bibliografia: "{key}"',
                suggestion="Inclua a referência ou corrija a chave." + _closest(key.lower(), known),
            )
            for key, offset in refs.citations
            if key.lower() not in refs.bibliography
        ]


_ACRONYM_RE = re.compile(r"(?<![\w.@/\\-])([A-Z][A-Z0-9]{1,5}(?:-[A-Z0-9]{1,4})?)(?:s|'s|’s)?(?![\w@/])")


class UndefinedAcronymRule(BaseRule):
    meta = RuleMeta(
        id="AC002",
        name="undefined-acronym",
        category="lexical",
        default_severity=Severity.INFO,
        description="Aponta siglas repetidas que nunca são explicadas.",
        why="Quem é de outra área pode não conhecer a sigla.",
        example_bad="Treinamos a RNR por dez épocas. (RNR nunca é explicada.)",
        example_good="Treinamos uma rede neural recorrente (RNR) por dez épocas.",
    )

    MIN_USES = 3

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        text = " ".join(p.text for p in doc.paragraphs)
        uses: dict[str, list] = {}
        for sentence in doc.sentences:
            letters = [c for c in sentence.text if c.isalpha()]
            if sum(c.isupper() for c in letters) > len(letters) / 2:
                continue  # a heading or a line written in capitals
            for m in _ACRONYM_RE.finditer(sentence.text):
                name = m.group(1)
                if sum(c.isalpha() for c in name) >= 2 and not doc.is_code(sentence.offsets[m.start()]):
                    uses.setdefault(name, []).append((sentence, m.start(1)))

        issues: list[Issue] = []
        for name, places in uses.items():
            base = name.split("-")[0]
            if (
                len(places) < self.MIN_USES
                or name in COMMON_ACRONYMS
                or base in COMMON_ACRONYMS
                or name.lower() in config.ignore_terms
                or re.fullmatch(r"[IVXLC]+|(?:RQ|H|Q|T|S|P)+\d+", name)  # numerals, research questions, hypotheses
                or _is_defined(name, text, doc)
                or (base != name and _is_defined(base, text, doc))
            ):
                continue
            sentence, start = places[0]
            issues.append(
                Issue(
                    rule_id=self.meta.id,
                    severity=severity,
                    line=sentence.line,
                    offset=sentence.offsets[start],
                    section=sentence.section,
                    match=name,
                    message=f'Sigla usada {len(places)} vezes sem explicação: "{name}"',
                    suggestion=f"Na primeira vez, escreva o nome por extenso seguido de ({name}), ou inclua a sigla em ignore_terms.",
                    excerpt=make_excerpt(sentence.text),
                )
            )
        return issues


def _is_defined(name: str, text: str, doc: Document) -> bool:
    escaped = re.escape(name)
    # "long form (ABC)", "long form (ABCs, ...)", "ABC (long form)", "ABC stands for", "ABC, the ..."
    if re.search(rf"[(\[][^()\[\]]{{0,40}}\b{escaped}s?\b[^()\[\]]{{0,40}}[)\]]", text):
        return True
    if re.search(rf"\b{escaped}s?\s*(?:\((?=[^()]*[a-zà-ü]{{3}}[^()]*\s)|(?:significa|designa|corresponde a|é a sigla)\b)", text):
        return True
    # \newacronym{abc}{ABC}{...}, \acrodef{ABC}{...}, \DeclareAcronym{abc}{short=ABC, ...}
    if re.search(rf"\\(?:newacronym|acro|acrodef|newabbreviation|DeclareAcronym|nomenclature)\b[^\n]*\b{escaped}\b|\\item\s*\[\s*{escaped}\s*\]", doc.raw_text):
        return True
    # The initials of consecutive words spell the acronym somewhere in the text
    letters = [c for c in name.lower() if c.isalpha()]
    pattern = r"\b" + r"[\s-]+(?:(?:de|da|do|das|dos|e|em|para|com|a|o|of|the|and|for|in)\s+)?".join(rf"{c}[a-zà-ü]+" for c in letters)
    return len(letters) >= 3 and bool(re.search(pattern, text, re.IGNORECASE))
