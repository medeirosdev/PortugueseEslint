"""LaTeX and academic formatting rules: AI bold-lead lists, bullet overuse, ungrounded citations, typography."""

from __future__ import annotations

import re

from portugueseeslint.config import LintConfig
from portugueseeslint.lexicons.academic_data import VAGUE_LITERATURE_CLAIMS
from portugueseeslint.models import CodeInventory, Document, Fix, Issue, RuleMeta, Severity
from portugueseeslint.rules.base import BaseRule, make_excerpt

_VAGUE_CLAIM_RES = [re.compile(p, re.IGNORECASE) for p in VAGUE_LITERATURE_CLAIMS]
_LEAKED_MD_BOLD_RE = re.compile(r"\*\*[^*\n]{2,}\*\*")


class BoldLeadListRule(BaseRule):
    meta = RuleMeta(
        id="LX001",
        ai_pattern=True,
        name="ai-bold-lead-bullets",
        category="latex",
        default_severity=Severity.WARNING,
        description="Aponta listas em que cada item segue '\\item \\textbf{Rótulo:} explicação'.",
        why="Transformar o argumento em lista com rótulos em negrito é um dos padrões de IA mais reconhecíveis.",
        example_bad="\\item \\textbf{Eficiência:} o sistema é rápido. \\item \\textbf{Escala:} ele cresce bem.",
        example_good="Um parágrafo que explica latência e escala com números.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        for lb in doc.list_blocks:
            if lb.env_name == "description":
                continue  # labelled by design
            # Human papers often number a pair of labelled cases, so enumerate needs a third item
            minimum = 3 if lb.env_name == "enumerate" else 2
            if len(lb.items) >= minimum and lb.bold_lead_count >= 2:
                ratio = lb.bold_lead_count / len(lb.items)
                if ratio >= 0.6:
                    issues.append(
                        Issue(
                            rule_id=self.meta.id,
                            severity=severity,
                            line=lb.line,
                            end_line=lb.end_line,
                            section=lb.section,
                            message=(
                                f"Lista com rótulos em negrito ({lb.bold_lead_count}/{len(lb.items)} itens "
                                f"em {lb.env_name}), comum em texto de IA."
                            ),
                            suggestion="Transforme a lista em parágrafos ligados. Deixe listas para enumerações reais.",
                        )
                    )
        return issues


class ExcessiveBulletListsRule(BaseRule):
    meta = RuleMeta(
        id="LX002",
        name="excessive-bullet-lists",
        category="latex",
        default_severity=Severity.WARNING,
        description="Aponta seções dominadas por listas.",
        why="O artigo argumenta em parágrafos. Seções só com listas parecem slides.",
        example_bad="Uma seção com 70% das palavras em listas.",
        example_good="Parágrafos ligados, com listas só para hipóteses, etapas ou contribuições.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        if config.allow_heavy_lists:
            return []
        issues: list[Issue] = []
        for sec in doc.sections:
            if len(sec.list_blocks) == 0:
                continue
            list_words = sum(p.word_count for p in sec.paragraphs if p.is_list_item)
            total_words = sec.word_count
            if total_words >= 50 and (list_words / total_words) > 0.50:
                pct = int(round(100 * list_words / total_words))
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=sec.list_blocks[0].line,
                        end_line=sec.list_blocks[-1].end_line,
                        section=sec.title,
                        message=f'A seção "{sec.title}" tem {pct}% do texto em listas.',
                        suggestion="Leve os itens para parágrafos, para que o argumento tenha sequência.",
                    )
                )
        return issues


class UngroundedCitationRule(BaseRule):
    meta = RuleMeta(
        id="LX003",
        name="ungrounded-literature-claim",
        category="latex",
        default_severity=Severity.WARNING,
        description="Aponta afirmações vagas sobre a literatura ('Estudos recentes mostram...') sem citação.",
        why="A IA costuma citar autoridades anônimas, sem fonte.",
        example_bad="Estudos recentes mostram que a poda reduz o consumo de energia.",
        example_good="A poda estruturada reduz a energia em até 31% \\cite{han2023}.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        for sec in doc.sections:
            if sec.kind == "abstract":
                continue
            for s in sec.sentences:
                if s.has_citation:
                    continue
                for regex in _VAGUE_CLAIM_RES:
                    m = regex.search(s.text)
                    if m:
                        issues.append(
                            Issue(
                                rule_id=self.meta.id,
                                severity=severity,
                                line=s.line,
                                offset=s.start,
                                end_line=s.end_line,
                                section=sec.title,
                                message=f'Afirmação sobre a literatura sem citação: "{m.group(0)}"',
                                suggestion="Cite a fonte com \\cite{...} e diga o resultado específico.",
                                excerpt=make_excerpt(s.text),
                            )
                        )
                        break
        return issues


class LatexTypographyHygieneRule(BaseRule):
    meta = RuleMeta(
        id="LX004",
        name="latex-typography-hygiene",
        category="latex",
        default_severity=Severity.INFO,
        description="Aponta aspas retas e Markdown (**negrito**) dentro de arquivos LaTeX.",
        why="A IA às vezes deixa Markdown ou aspas retas no .tex.",
        example_bad='Esta é uma "contribuição" **central**.',
        example_good="Esta é uma ``contribuição'' \\textbf{central}.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        if doc.doc_format != "latex":
            return []
        issues: list[Issue] = []
        for sentence in doc.sentences:
            common = {
                "rule_id": self.meta.id,
                "line": sentence.line,
                "section": sentence.section,
                "excerpt": make_excerpt(sentence.text),
            }
            for m in _LEAKED_MD_BOLD_RE.finditer(sentence.text):
                start, end = sentence.offsets[m.start()], sentence.offsets[m.end() - 1] + 1
                literal = doc.raw_text[start:end] == m.group(0)
                issues.append(
                    Issue(
                        severity=Severity.ERROR if severity != Severity.INFO else Severity.WARNING,
                        offset=start,
                        match=m.group(0),
                        message="Negrito do Markdown (**...**) dentro do LaTeX.",
                        suggestion="Troque **texto** por \\textbf{texto}.",
                        fix=Fix(start, end, "\\textbf{" + m.group(0)[2:-2] + "}") if literal else None,
                        **common,
                    )
                )
            # The parser turns ``x'' into "x", so check the source for a literal straight quote.
            straight = [
                off
                for ch, off in zip(sentence.text, sentence.offsets)
                if ch == '"' and doc.raw_text[off] == '"' and not doc.is_code(off)
            ]
            if straight:
                issues.append(
                    Issue(
                        severity=severity,
                        offset=straight[0],
                        message='Aspas retas ("...") no texto em LaTeX.',
                        suggestion="Use as aspas do LaTeX: ``texto''.",
                        **common,
                    )
                )
        return issues
