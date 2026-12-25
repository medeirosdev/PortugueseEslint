"""Lexical rules: AI clichés, openings, weak hedges, zombie nouns, C2 inflation, hype, register."""

from __future__ import annotations

import re

from portugueseeslint.config import LintConfig
from portugueseeslint.fixes import inside_quotes, suggest_fix
from portugueseeslint.lexicons.academic_data import (
    _OBJECT,
    AI_CLICHES,
    AI_OPENINGS,
    EMPTY_INTENSIFIERS,
    INFLATED_WORDS,
    INFORMAL_PHRASES,
    NOMINAL_VERBS,
    NOMINALIZATIONS,
    OVERUSED_BY_AI,
    SPOKEN_FORMS,
    WEAK_HEDGES,
    ZOMBIE_NOUNS,
    Term,
)
from portugueseeslint.models import CodeInventory, Document, Issue, RuleMeta, Severity
from portugueseeslint.rules.base import BaseRule, make_excerpt

Pattern = tuple[re.Pattern, str, str]


def _compile_terms(terms: list[Term]) -> list[Pattern]:
    return [(re.compile(rf"(?<!\w)(?:{regex})(?!\w)", re.IGNORECASE), name, sug) for name, regex, sug in terms]


def _compile_phrase_map(phrase_map: dict[str, str]) -> list[Pattern]:
    # Sort longest phrases first so that they match before shorter substrings
    items = sorted(phrase_map.items(), key=lambda kv: len(kv[0]), reverse=True)
    return _compile_terms([(phrase, re.escape(phrase), suggestion) for phrase, suggestion in items])


_CLICHE_PATTERNS = _compile_terms(AI_CLICHES)
_OPENING_PATTERNS = [(re.compile(pat, re.IGNORECASE), sug) for pat, sug in AI_OPENINGS]
_HEDGE_PATTERNS = _compile_terms(WEAK_HEDGES)
_PASSIVE_VERBS = r"(?:foi|foram|é|são|será|serão) (?:realizad|efetuad|executad|conduzid|feit)[oa]s?"
_ARTICLE = "(?:a |o |as |os |à |ao |uma |um )?"
_ZOMBIE_PATTERNS = _compile_terms(
    [
        *((noun, rf"{_PASSIVE_VERBS} {_ARTICLE}{noun} {_OBJECT}", f"{verb}, com sujeito claro") for noun, verb in NOMINALIZATIONS.items()),
        *((noun, rf"{NOMINAL_VERBS} {_ARTICLE}{noun} {_OBJECT}", verb) for noun, verb in NOMINALIZATIONS.items()),
        *ZOMBIE_NOUNS,
    ]
)
_INFLATED_PATTERNS = _compile_terms(INFLATED_WORDS)
_INTENSIFIER_PATTERNS = _compile_terms(EMPTY_INTENSIFIERS)
_INFORMAL_PATTERNS = _compile_terms(INFORMAL_PHRASES)
_SPOKEN_PATTERNS = _compile_terms(SPOKEN_FORMS)
_BANLIST_LABEL = "Expressão proibida no projeto"


def _scan_phrase_patterns(
    doc: Document,
    config: LintConfig,
    rule_id: str,
    severity: Severity,
    patterns: list[Pattern],
    label: str,
    claimed_by: list[Pattern] | None = None,
) -> list[Issue]:
    """Flag every listed phrase, except in inline code, in quotations, or where ``claimed_by`` already matches."""
    issues: list[Issue] = []

    for sentence in doc.sentences:
        claimed_spans = [m.span() for regex, _, _ in claimed_by or () for m in regex.finditer(sentence.text)]
        for regex, phrase, suggestion in patterns:
            if phrase.lower() in config.ignore_terms:
                continue
            for m in regex.finditer(sentence.text):
                start, end = m.span()
                if m.group(0).lower() in config.ignore_terms:
                    continue
                # Avoid double-flagging overlapping substrings
                if any(not (end <= cs or start >= ce) for cs, ce in claimed_spans):
                    continue
                claimed_spans.append((start, end))
                matched = m.group(0)
                if doc.is_code(sentence.offsets[start]):
                    continue
                if label != _BANLIST_LABEL and inside_quotes(sentence.text, start):
                    continue
                issues.append(
                    Issue(
                        rule_id=rule_id,
                        severity=severity,
                        line=sentence.line,
                        offset=sentence.offsets[start],
                        end_line=sentence.end_line,
                        section=sentence.section,
                        message=f'{label}: "{matched}"',
                        suggestion=f"Sugestão: {suggestion}",
                        match=matched,
                        fix=suggest_fix(sentence, start, end, doc.raw_text),
                        excerpt=make_excerpt(sentence.text),
                    )
                )
    return issues


class AIClicheRule(BaseRule):
    meta = RuleMeta(
        id="AI001",
        ai_pattern=True,
        name="ai-cliche-vocabulary",
        category="lexical",
        default_severity=Severity.ERROR,
        description="Aponta clichês e chavões típicos de texto gerado por IA.",
        why="Expressões como 'tapeçaria', 'mergulhar em' e 'divisor de águas' soam artificiais e tiram a precisão do texto.",
        example_bad="Este estudo mergulha na intrincada relação entre filas e memória.",
        example_good="Este estudo mede como o tamanho da fila afeta o uso de memória.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        return _scan_phrase_patterns(
            doc,
            config,
            self.meta.id,
            severity,
            _CLICHE_PATTERNS,
            "Clichê de IA",
            claimed_by=_compile_phrase_map(config.custom_banlist),
        )


class CustomBanlistRule(BaseRule):
    meta = RuleMeta(
        id="CB001",
        name="custom-banlist",
        category="lexical",
        default_severity=Severity.ERROR,
        description="Aponta as expressões listadas em custom_banlist na configuração do projeto.",
        why="Cada projeto tem termos gastos ou imprecisos. Esta regra funciona mesmo com AI001 desligada.",
        example_bad="Uma expressão da sua lista, como 'caixa-preta mágica'.",
        example_good="A troca que você configurou, como 'modelo sem explicação'.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        if not config.custom_banlist:
            return []
        patterns = _compile_phrase_map(config.custom_banlist)
        return _scan_phrase_patterns(doc, config, self.meta.id, severity, patterns, _BANLIST_LABEL)


class AIOpeningRule(BaseRule):
    meta = RuleMeta(
        id="AI002",
        ai_pattern=True,
        name="generic-ai-opening",
        category="lexical",
        default_severity=Severity.ERROR,
        description="Aponta aberturas genéricas no início do parágrafo.",
        why="Frases como 'No cenário atual, cada vez mais...' gastam o tempo do leitor antes do problema de pesquisa.",
        example_bad="Em um mundo cada vez mais conectado, testar software tornou-se crucial.",
        example_good="Testes automáticos deixam passar 34% das falhas de concorrência em serviços distribuídos.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        for para in doc.paragraphs:
            if not para.sentences:
                continue
            first = para.sentences[0]
            for regex, suggestion in _OPENING_PATTERNS:
                m = regex.search(first.text)
                if m:
                    issues.append(
                        Issue(
                            rule_id=self.meta.id,
                            severity=severity,
                            line=first.line,
                            offset=first.start,
                            end_line=first.end_line,
                            section=first.section,
                            message=f'Abertura genérica: "{m.group(0)}"',
                            suggestion=suggestion,
                            excerpt=make_excerpt(first.text),
                        )
                    )
                    break
        return issues


_OVERUSED_PATTERNS = [
    (name, re.compile(rf"(?<!\w)(?:{pattern})(?!\w)", re.IGNORECASE), suggestion)
    for name, pattern, suggestion in OVERUSED_BY_AI
]


class OverusedPhrasingRule(BaseRule):
    meta = RuleMeta(
        id="AI007",
        name="stacked-ai-phrasing",
        ai_pattern=True,
        category="lexical",
        default_severity=Severity.WARNING,
        description="Aponta expressões que a IA repete, quando várias aparecem próximas.",
        why="Cada expressão é normal sozinha. Várias em menos de 200 palavras dão ao texto um tom de modelo pronto.",
        example_bad="Esta abordagem inovadora desempenha um papel crucial e tem implicações significativas.",
        example_good="A política de cache reduz a latência p99 em 31%, e clusters menores passam a atingir a mesma meta.",
    )

    WINDOW_WORDS = 200
    MIN_DISTINCT = 3
    ERROR_DISTINCT = 4

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        for section in doc.sections:
            hits = []  # (word position, name, sentence, match, suggestion)
            position = 0
            for sentence in section.sentences:
                for name, regex, suggestion in _OVERUSED_PATTERNS:
                    if name in config.ignore_terms:
                        continue
                    m = regex.search(sentence.text)
                    if m and not doc.is_code(sentence.offsets[m.start()]):
                        hits.append((position, name, sentence, m, suggestion))
                position += sentence.word_count

            # The size of the largest group of distinct phrases that each hit belongs to
            size = [0] * len(hits)
            for first in range(len(hits)):
                group = [i for i in range(first, len(hits)) if hits[i][0] - hits[first][0] <= self.WINDOW_WORDS]
                distinct = len({hits[i][1] for i in group})
                for i in group:
                    size[i] = max(size[i], distinct)

            for (_, _, sentence, m, suggestion), distinct in zip(hits, size):
                if distinct < self.MIN_DISTINCT:
                    continue
                stacked = distinct >= self.ERROR_DISTINCT and severity is Severity.WARNING
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=Severity.ERROR if stacked else severity,
                        line=sentence.line,
                        offset=sentence.offsets[m.start()],
                        end_line=sentence.end_line,
                        section=sentence.section,
                        match=m.group(0),
                        message=f'Expressão típica de IA, uma de {distinct} próximas: "{m.group(0)}"',
                        suggestion=f"Sugestão: {suggestion}",
                        excerpt=make_excerpt(sentence.text),
                    )
                )
        return issues


class WeakHedgeRule(BaseRule):
    meta = RuleMeta(
        id="AI003",
        name="weak-academic-hedge",
        category="lexical",
        default_severity=Severity.WARNING,
        description="Aponta enchimento e sinalizações vazias.",
        why="Expressões como 'vale ressaltar que' não informam nada e atrasam a leitura.",
        example_bad="Vale ressaltar que a latência aumentou devido ao fato de que o cache estava vazio.",
        example_good="A latência aumentou porque o cache estava vazio.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        return _scan_phrase_patterns(
            doc, config, self.meta.id, severity, _HEDGE_PATTERNS, "Enchimento"
        )


class ZombieNounRule(BaseRule):
    meta = RuleMeta(
        id="AI004",
        name="zombie-nouns",
        category="lexical",
        default_severity=Severity.WARNING,
        description="Aponta verbo vazio com substantivo no lugar de um verbo direto.",
        why="O verbo direto deixa a frase mais curta e mostra quem faz o quê.",
        example_bad="Foi realizada a análise dos dados.",
        example_good="Analisamos os dados.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        return _scan_phrase_patterns(
            doc, config, self.meta.id, severity, _ZOMBIE_PATTERNS, "Verbo escondido em substantivo"
        )


class InflatedVocabRule(BaseRule):
    meta = RuleMeta(
        id="AI005",
        name="inflated-vocabulary",
        category="lexical",
        default_severity=Severity.WARNING,
        description="Aponta palavras rebuscadas quando há uma forma simples.",
        why="A boa ciência usa verbos simples ('explicar', 'permitir') em vez de 'elucidar' e 'ensejar'.",
        example_bad="O supracitado método enseja a elucidação do fenômeno.",
        example_good="Esse método permite explicar o fenômeno.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        return _scan_phrase_patterns(
            doc, config, self.meta.id, severity, _INFLATED_PATTERNS, "Palavra rebuscada"
        )


class EmptyIntensifierRule(BaseRule):
    meta = RuleMeta(
        id="AI006",
        name="empty-intensifiers-hype",
        category="lexical",
        default_severity=Severity.WARNING,
        description="Aponta exagero e intensificadores sem medida.",
        why="O texto acadêmico se apoia em medidas, e não em 'drasticamente' ou 'sem precedentes'.",
        example_bad="O modelo revolucionário supera drasticamente os anteriores.",
        example_good="O modelo reduz o erro em 14,2% em relação à referência.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        return _scan_phrase_patterns(
            doc, config, self.meta.id, severity, _INTENSIFIER_PATTERNS, "Exagero sem medida"
        )


class AcademicRegisterRule(BaseRule):
    meta = RuleMeta(
        id="AC001",
        name="academic-register",
        category="lexical",
        default_severity=Severity.WARNING,
        description="Aponta contrações da fala e coloquialismos.",
        why="O texto acadêmico pode ser simples sem soar como conversa.",
        example_bad="A gente tirou um monte de dados pra simplificar.",
        example_good="Retiramos 120 registros para simplificar a análise.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        patterns = _INFORMAL_PATTERNS if config.allow_informal else _SPOKEN_PATTERNS + _INFORMAL_PATTERNS
        return _scan_phrase_patterns(doc, config, self.meta.id, severity, patterns, "Expressão informal")
