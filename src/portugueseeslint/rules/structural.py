"""Structural AI pattern rules: formulaic contrasts, triads, em-dashes, transitions, passive clusters, conclusions."""

from __future__ import annotations

import re

from portugueseeslint.config import LintConfig
from portugueseeslint.lexicons.academic_data import (
    AI_CONCLUSIONS,
    CONTRAST_PATTERNS,
    IRREGULAR_PARTICIPLES,
    MECHANICAL_TRANSITIONS,
    STATIVE_PARTICIPLES,
    TRIAD_BUZZWORDS,
)
from portugueseeslint.models import CodeInventory, Document, Issue, RuleMeta, Severity
from portugueseeslint.rules.base import BaseRule, make_excerpt

_CONTRAST_RES = [(re.compile(pat, re.IGNORECASE), sug) for pat, sug in CONTRAST_PATTERNS]
_CONCLUSION_RES = [(re.compile(pat, re.IGNORECASE), sug) for pat, sug in AI_CONCLUSIONS]
_TRIAD_RE = re.compile(
    r"\b([^\W\d_][\w-]{2,}),\s+([^\W\d_][\w-]{2,}),?\s+e\s+([^\W\d_][\w-]{2,})\b",
    re.IGNORECASE,
)
# In Portuguese, a spaced en dash often replaces the em dash
_EM_DASH_RE = re.compile(r"---|—|(?<=\s)(?:–|--)(?=\s)")
_TRANSITION_START_RE = re.compile(
    r"^(?:" + "|".join(re.escape(t) for t in MECHANICAL_TRANSITIONS) + r")\b[,]?",
    re.IGNORECASE,
)
_PASSIVE_RE = re.compile(
    r"\b(?:é|são|era|eram|foi|foram|será|serão|seria|seriam|ser|serem|sido|sendo|fosse|fossem)\s+"
    r"(?:(?:não|então|também|ainda|já|\w+mente)\s+)*(\w+)\b",
    re.IGNORECASE,
)


# Passiva sintética: "coletaram-se os dados", "utilizou-se o teste" ("trata-se de" não é passiva)
_SE_PASSIVE_RE = re.compile(r"\b(?!tratou)\w+(?:ou|aram|eram|iram|eu|iu)-se\b", re.IGNORECASE)


def _is_passive_sentence(text: str) -> bool:
    for m in _PASSIVE_RE.finditer(text):
        participle = m.group(1).lower()
        if participle in STATIVE_PARTICIPLES:
            continue
        if participle in IRREGULAR_PARTICIPLES:
            return True
        if len(participle) >= 5 and re.search(r"[aií]d[oa]s?$", participle):
            return True
    return bool(_SE_PASSIVE_RE.search(text))


class FormulaicContrastRule(BaseRule):
    meta = RuleMeta(
        id="ST001",
        ai_pattern=True,
        name="formulaic-ai-contrast",
        category="structural",
        default_severity=Severity.ERROR,
        description="Aponta contrastes de efeito repetitivos ('Não é apenas X, é Y').",
        why="O contraste binário pronto é uma das marcas mais visíveis de texto gerado por IA.",
        example_bad="Não é apenas um cache mais rápido; é uma nova forma de pensar a memória.",
        example_good="Este cache reduz em 22% as falhas de L2 em cargas aleatórias.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        for sentence in doc.sentences:
            for regex, suggestion in _CONTRAST_RES:
                if regex.search(sentence.text):
                    issues.append(
                        Issue(
                            rule_id=self.meta.id,
                            severity=severity,
                            line=sentence.line,
                            offset=sentence.start,
                            end_line=sentence.end_line,
                            section=sentence.section,
                            message="Contraste formulaico, comum em texto de IA.",
                            suggestion=suggestion,
                            excerpt=make_excerpt(sentence.text),
                        )
                    )
                    break
        return issues


class EmptyTriadRule(BaseRule):
    meta = RuleMeta(
        id="ST002",
        ai_pattern=True,
        name="empty-rule-of-three",
        category="structural",
        default_severity=Severity.WARNING,
        description="Aponta trios de adjetivos vagos ('robusto, escalável e eficiente').",
        why="Modelos de IA preferem três elogios a uma propriedade medida.",
        example_bad="A arquitetura é robusta, escalável e eficiente.",
        example_good="A arquitetura atende 12.000 requisições/s com latência p99 de 8 ms.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        for sentence in doc.sentences:
            for m in _TRIAD_RE.finditer(sentence.text):
                w1, w2, w3 = m.group(1).lower(), m.group(2).lower(), m.group(3).lower()
                hits = sum(1 for w in (w1, w2, w3) if w.startswith(TRIAD_BUZZWORDS))
                if hits >= 2:
                    issues.append(
                        Issue(
                            rule_id=self.meta.id,
                            severity=severity,
                            line=sentence.line,
                            offset=sentence.start,
                            end_line=sentence.end_line,
                            section=sentence.section,
                            message=f'Trio de adjetivos vagos: "{m.group(0)}"',
                            suggestion="Troque os adjetivos por uma ou duas propriedades medidas.",
                            excerpt=make_excerpt(sentence.text),
                        )
                    )
        return issues


class EmDashOveruseRule(BaseRule):
    meta = RuleMeta(
        id="ST003",
        name="em-dash-overuse",
        category="structural",
        default_severity=Severity.WARNING,
        description="Aponta excesso de travessões no texto.",
        why="Muitos travessões quebram a leitura. Use pontos, vírgulas ou parênteses.",
        example_bad="O modelo — treinado em lotes pequenos — convergiu rápido — e superou os demais.",
        example_good="Treinado em lotes pequenos, o modelo convergiu mais rápido que os demais.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        total_dashes = 0
        total_words = 0

        for para in doc.paragraphs:
            total_words += para.word_count
            count = len(_EM_DASH_RE.findall(para.text))
            total_dashes += count
            if count > config.max_em_dashes_per_paragraph:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=para.line,
                        offset=para.start,
                        end_line=para.end_line,
                        section=para.section,
                        message=f"O parágrafo tem {count} travessões (limite: {config.max_em_dashes_per_paragraph}).",
                        suggestion="Use vírgulas, parênteses ou frases separadas.",
                        excerpt=make_excerpt(para.text),
                    )
                )

        if total_words >= 200:
            allowed = max(2, int((total_words / 500.0) * config.max_em_dashes_per_500_words + 0.999))
            if total_dashes > allowed and not issues:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=1,
                        section="Documento",
                        message=f"O documento tem {total_dashes} travessões em {total_words} palavras (limite: {allowed}).",
                        suggestion="Reduza os travessões. Prefira pontos e orações simples.",
                    )
                )
        return issues


class MechanicalTransitionRule(BaseRule):
    meta = RuleMeta(
        id="ST004",
        name="mechanical-transitions",
        category="structural",
        default_severity=Severity.WARNING,
        description="Aponta conectivos empilhados no início de frases ou parágrafos (Além disso, Ademais, Portanto).",
        why="Começar frases seguidas com conectivos cria um ritmo mecânico.",
        example_bad="Além disso, testamos X. Ademais, comparamos Y. Adicionalmente, registramos Z.",
        example_good="Também testamos X, comparamos com Y e registramos Z em cada execução.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        limit = config.max_consecutive_transitions

        # 1. Consecutive sentences within a paragraph
        for para in doc.paragraphs:
            streak: list[tuple[int, str]] = []
            for s in para.sentences:
                m = _TRANSITION_START_RE.match(s.text)
                if m:
                    streak.append((s.line, m.group(0).rstrip(",")))
                else:
                    if len(streak) >= limit:
                        words = ", ".join(w for _, w in streak)
                        issues.append(
                            Issue(
                                rule_id=self.meta.id,
                                severity=severity,
                                line=streak[0][0],
                                end_line=streak[-1][0],
                                section=para.section,
                                message=f"Frases seguidas começam com conectivos ({words}).",
                                suggestion="Ligue as ideias pelo assunto e pela lógica, sem empilhar conectivos.",
                                excerpt=make_excerpt(para.text),
                            )
                        )
                    streak = []
            if len(streak) >= limit:
                words = ", ".join(w for _, w in streak)
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=streak[0][0],
                        end_line=streak[-1][0],
                        section=para.section,
                        message=f"Frases seguidas começam com conectivos ({words}).",
                        suggestion="Ligue as ideias pelo assunto e pela lógica, sem empilhar conectivos.",
                        excerpt=make_excerpt(para.text),
                    )
                )

        # 2. Consecutive paragraphs starting with mechanical transitions inside a section
        for sec in doc.sections:
            prose_paras = [p for p in sec.paragraphs if p.kind == "prose" and p.sentences]
            p_streak: list[tuple[int, str]] = []
            for p in prose_paras:
                m = _TRANSITION_START_RE.match(p.sentences[0].text)
                if m:
                    p_streak.append((p.line, m.group(0).rstrip(",")))
                else:
                    if len(p_streak) >= limit:
                        words = ", ".join(w for _, w in p_streak)
                        issues.append(
                            Issue(
                                rule_id=self.meta.id,
                                severity=severity,
                                line=p_streak[0][0],
                                end_line=p_streak[-1][0],
                                section=sec.title,
                                message=f"Parágrafos seguidos começam com conectivos ({words}).",
                                suggestion="Abra o parágrafo com a ideia principal, não com um conectivo.",
                            )
                        )
                    p_streak = []
            if len(p_streak) >= limit:
                words = ", ".join(w for _, w in p_streak)
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=p_streak[0][0],
                        end_line=p_streak[-1][0],
                        section=sec.title,
                        message=f"Parágrafos seguidos começam com conectivos ({words}).",
                        suggestion="Abra o parágrafo com a ideia principal, não com um conectivo.",
                    )
                )

        return issues


class PassiveClusterRule(BaseRule):
    meta = RuleMeta(
        id="ST005",
        name="passive-voice-cluster",
        category="structural",
        default_severity=Severity.WARNING,
        description="Aponta sequências longas de frases na voz passiva, analítica ou com -se.",
        why="A passiva é normal na metodologia, mas em sequência ela esconde quem fez o quê.",
        example_bad="Os dados foram coletados. As variáveis foram extraídas. O modelo foi treinado. Utilizou-se o teste t.",
        example_good="Coletamos os dados, extraímos 14 variáveis e treinamos o modelo.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        limit = config.max_consecutive_passive

        for para in doc.paragraphs:
            if para.kind != "prose":
                continue
            streak: list[int] = []
            for s in para.sentences:
                if _is_passive_sentence(s.text):
                    streak.append(s.line)
                else:
                    if len(streak) >= limit:
                        issues.append(
                            Issue(
                                rule_id=self.meta.id,
                                severity=severity,
                                line=streak[0],
                                end_line=streak[-1],
                                section=para.section,
                                message=f"{len(streak)} frases seguidas na voz passiva.",
                                suggestion="Passe ao menos uma para a voz ativa, com sujeito claro ('Coletamos', 'O algoritmo').",
                                excerpt=make_excerpt(para.text),
                            )
                        )
                    streak = []
            if len(streak) >= limit:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=streak[0],
                        end_line=streak[-1],
                        section=para.section,
                        message=f"{len(streak)} frases seguidas na voz passiva.",
                        suggestion="Passe ao menos uma para a voz ativa, com sujeito claro ('Coletamos', 'O algoritmo').",
                        excerpt=make_excerpt(para.text),
                    )
                )
        return issues


class FormulaicConclusionRule(BaseRule):
    meta = RuleMeta(
        id="ST006",
        ai_pattern=True,
        name="formulaic-ai-conclusion",
        category="structural",
        default_severity=Severity.WARNING,
        description="Aponta conclusões prontas e promessas vagas de trabalhos futuros.",
        why="Uma boa conclusão resume achados e nomeia perguntas em aberto, sem 'Em conclusão, este trabalho...'.",
        example_bad="Em suma, este estudo abre novos caminhos para futuras pesquisas.",
        example_good="A política de cache reduziu a latência mediana em 19%. Falta testar a invalidação em vários nós.",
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
            # Check conclusion sections or the final paragraph of the document
            is_target = sec.kind == "conclusion" or sec is doc.sections[-1]
            if not is_target:
                continue
            for sentence in sec.sentences:
                for regex, suggestion in _CONCLUSION_RES:
                    if regex.search(sentence.text):
                        issues.append(
                            Issue(
                                rule_id=self.meta.id,
                                severity=severity,
                                line=sentence.line,
                                offset=sentence.start,
                                end_line=sentence.end_line,
                                section=sentence.section,
                                message="Conclusão formulaica, comum em texto de IA.",
                                suggestion=suggestion,
                                excerpt=make_excerpt(sentence.text),
                            )
                        )
                        break
        return issues
