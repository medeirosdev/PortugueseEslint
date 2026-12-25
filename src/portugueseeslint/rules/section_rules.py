"""Section-aware academic rules: Abstract discipline and Abstract-Conclusion echo."""

from __future__ import annotations

import re

from portugueseeslint.config import LintConfig
from portugueseeslint.models import CodeInventory, Document, Issue, RuleMeta, Severity
from portugueseeslint.rules.base import BaseRule

_STOPWORDS = frozenset(
    """
    para como mais pelo pela pelos pelas entre sobre este esta estes estas esse essa esses essas isso isto aquele
    aquela qual quais cujo cuja onde quando também ainda após desde durante através cada outro outra outros outras
    foram seja sejam sido sendo será serão eram está estão pode podem deve devem teve tiveram tinha havia mesmo mesma
    muito muita muitos muitas assim além forma partir trabalho estudo artigo pesquisa método resultados resultado
    mostra mostram objetivo análise dados presente proposta proposto meio parte
    """.split()
)


def _content_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[^\W\d_]{4,}", text.lower()) if w not in _STOPWORDS}


class AbstractDisciplineRule(BaseRule):
    meta = RuleMeta(
        id="SC001",
        name="abstract-discipline",
        category="section",
        default_severity=Severity.WARNING,
        description="Confere o tamanho do resumo e a ausência de citações nele.",
        why="O resumo circula sozinho nas bases de dados. A ABNT NBR 6028 pede 100 a 250 palavras em artigos e 150 a 500 em trabalhos acadêmicos.",
        example_bad="Um resumo de 340 palavras com \\cite{silva2023}.",
        example_good="Um resumo de 150 a 200 palavras com problema, método e resultado medido.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        abstract_secs = [s for s in doc.sections if s.kind == "abstract"]
        for sec in abstract_secs:
            wc = sec.word_count
            if wc > config.abstract_max_words:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=sec.line,
                        end_line=sec.end_line,
                        section=sec.title,
                        message=f"Resumo longo ({wc} palavras; limite {config.abstract_max_words}).",
                        suggestion="Reduza a 4 a 6 frases: problema, lacuna, método e resultado principal.",
                    )
                )
            elif 0 < wc < config.abstract_min_words:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=Severity.INFO,
                        line=sec.line,
                        end_line=sec.end_line,
                        section=sec.title,
                        message=f"Resumo curto ({wc} palavras; o usual é a partir de {config.abstract_min_words}).",
                        suggestion="Confira se o resumo traz contexto, método e ao menos um resultado concreto.",
                    )
                )

            if not config.allow_abstract_citations:
                for s in sec.sentences:
                    if s.has_citation:
                        issues.append(
                            Issue(
                                rule_id=self.meta.id,
                                severity=severity,
                                line=s.line,
                                offset=s.start,
                                end_line=s.end_line,
                                section=sec.title,
                                message="Citação dentro do resumo.",
                                suggestion="Retire a citação. O resumo deve ser lido sozinho (ABNT NBR 6028).",
                            )
                        )
        return issues


class AbstractConclusionEchoRule(BaseRule):
    meta = RuleMeta(
        id="SC002",
        name="abstract-conclusion-echo",
        category="section",
        default_severity=Severity.WARNING,
        description="Aponta conclusões que repetem o resumo.",
        why="A conclusão deve tratar de implicações, limitações e próximos passos.",
        example_bad="Uma conclusão com mais da metade das palavras do resumo.",
        example_good="Uma conclusão com a resposta principal, os limites e o próximo experimento.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        abstracts = [s for s in doc.sections if s.kind == "abstract" and s.word_count >= 25]
        conclusions = [s for s in doc.sections if s.kind == "conclusion" and s.word_count >= 25]
        if not abstracts or not conclusions:
            return []

        abs_words = _content_words(" ".join(p.text for p in abstracts[0].paragraphs))
        conc_sec = conclusions[-1]
        conc_words = _content_words(" ".join(p.text for p in conc_sec.paragraphs))
        if len(abs_words) < 8 or len(conc_words) < 8:
            return []

        overlap = len(abs_words & conc_words) / min(len(abs_words), len(conc_words))
        if overlap > config.max_abstract_conclusion_overlap:
            pct = int(round(overlap * 100))
            return [
                Issue(
                    rule_id=self.meta.id,
                    severity=severity,
                    line=conc_sec.line,
                    end_line=conc_sec.end_line,
                    section=conc_sec.title,
                    message=f"A conclusão repete o resumo ({pct}% das palavras de conteúdo em comum).",
                    suggestion="Trate de implicações, limitações e próximos passos em vez de repetir o resumo.",
                )
            ]
        return []
