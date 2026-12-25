"""Human readability & rhythm rules: sentence length, burstiness, paragraph walls, FK grade, clause overload."""

from __future__ import annotations

import re

from portugueseeslint.config import LintConfig
from portugueseeslint.models import CodeInventory, Document, Issue, RuleMeta, Severity
from portugueseeslint.parsers.common import flesch_ease, sentence_length_stats
from portugueseeslint.rules.base import BaseRule, make_excerpt

_SUBORDINATOR_RE = re.compile(
    r"\b(?:cuj[oa]s?|[oa]s? qua(?:l|is)|embora|enquanto|conquanto|uma vez que|visto que|já que|ainda que|mesmo que|"
    r"entretanto|contudo|todavia|no entanto|porém|além disso)\b",
    re.IGNORECASE,
)
_NUMBER_TOKEN_RE = re.compile(r"\b\d+(?:[.,]\d+)*%?")
_COMMA_RE = re.compile(r",(?!\d)|(?<!\d),")  # leaves out the decimal comma of 3,14
_QUE_RE = re.compile(r"\bque\b", re.IGNORECASE)
_PAREN_GROUP_RE = re.compile(r"\([^()]*\)")


class LongSentenceRule(BaseRule):
    meta = RuleMeta(
        id="RD001",
        name="long-sentence",
        category="readability",
        default_severity=Severity.WARNING,
        description="Aponta frases longas demais.",
        why="Uma frase longa obriga o leitor a guardar muita informação antes de chegar ao fim.",
        example_bad="Como o escalonador depende de uma trava global que bloqueia os processos sempre que as filas do disco enchem durante picos de tráfego, a latência sobe rapidamente em todos os clientes.",
        example_good="O escalonador usa uma trava global. Quando as filas enchem, ela bloqueia os processos e a latência sobe.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        for s in doc.sentences:
            wc = s.word_count
            if 0 < config.error_sentence_words < wc:
                eff_sev = Severity.ERROR if severity != Severity.INFO else Severity.WARNING
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=eff_sev,
                        line=s.line,
                        offset=s.start,
                        end_line=s.end_line,
                        section=s.section,
                        message=f"Frase muito longa ({wc} palavras; máximo {config.max_sentence_words}).",
                        suggestion="Divida em duas ou três frases, cada uma com uma ideia.",
                        excerpt=make_excerpt(s.text),
                    )
                )
            elif wc > config.max_sentence_words:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=s.line,
                        offset=s.start,
                        end_line=s.end_line,
                        section=s.section,
                        message=f"Frase longa ({wc} palavras; meta <= {config.max_sentence_words}).",
                        suggestion="Corte o excesso ou divida em duas frases.",
                        excerpt=make_excerpt(s.text),
                    )
                )
        return issues


class LowBurstinessRule(BaseRule):
    meta = RuleMeta(
        id="RD002",
        ai_pattern=True,
        name="monotonous-sentence-rhythm",
        category="readability",
        default_severity=Severity.WARNING,
        description="Aponta frases de tamanho uniforme, comuns em texto gerado por IA.",
        why="Quem escreve costuma alternar frases curtas (8 a 12 palavras) com explicações médias (18 a 24 palavras).",
        example_bad="Seis frases seguidas, todas com 18 a 21 palavras.",
        example_good="Alterne afirmações curtas com frases que explicam.",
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
            prose_sents = [s for s in sec.sentences if s.kind == "prose" and s.word_count >= 3]
            if len(prose_sents) < 5:
                continue
            mean, std = sentence_length_stats(prose_sents)
            # Crisp short-sentence sections (<14w avg) only trigger when rhythm is extremely flat
            effective_min_std = config.min_burstiness_std if mean >= 14.0 else min(2.4, config.min_burstiness_std)
            if std < effective_min_std:
                min_len = min(s.word_count for s in prose_sents)
                max_len = max(s.word_count for s in prose_sents)
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=sec.line,
                        end_line=sec.end_line,
                        section=sec.title,
                        message=(
                            f'Frases de tamanho parecido em "{sec.title}" '
                            f"(desvio={std:.1f}, {min_len} a {max_len} palavras, média={mean:.1f}; meta >= {config.min_burstiness_std})."
                        ),
                        suggestion="Varie o tamanho: inclua frases curtas e diretas (8 a 12 palavras).",
                    )
                )
        return issues


class WallOfTextRule(BaseRule):
    meta = RuleMeta(
        id="RD003",
        name="paragraph-wall-of-text",
        category="readability",
        default_severity=Severity.WARNING,
        description="Aponta parágrafos densos demais.",
        why="Um parágrafo por ideia, com 60 a 130 palavras, facilita a leitura.",
        example_bad="Um parágrafo de 220 palavras com problema, literatura e método.",
        example_good="Dois parágrafos, cada um aberto por sua ideia principal.",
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
            # Abstracts are normally single paragraphs and handled by SC001
            if sec.kind == "abstract":
                continue
            for para in sec.paragraphs:
                if para.kind != "prose":
                    continue
                if para.word_count > config.max_paragraph_words or len(para.sentences) > config.max_paragraph_sentences:
                    issues.append(
                        Issue(
                            rule_id=self.meta.id,
                            severity=severity,
                            line=para.line,
                            offset=para.start,
                            end_line=para.end_line,
                            section=sec.title,
                            message=(
                                f"Parágrafo denso ({para.word_count} palavras, {len(para.sentences)} frases; "
                                f"limite: {config.max_paragraph_words} palavras / {config.max_paragraph_sentences} frases)."
                            ),
                            suggestion="Divida em dois parágrafos, cada um com uma ideia clara.",
                            excerpt=make_excerpt(para.text),
                        )
                    )
        return issues


class ReadabilityCeilingRule(BaseRule):
    meta = RuleMeta(
        id="RD004",
        name="readability-ceiling",
        category="readability",
        default_severity=Severity.WARNING,
        description="Aponta seções com índice de Flesch (adaptado ao português) abaixo do mínimo.",
        why="O índice cai com frases longas e palavras de muitas sílabas. Quanto maior, mais fácil é o texto.",
        example_bad="Frases longas, cheias de substantivos abstratos, com Flesch perto de zero.",
        example_good="Frases mais curtas e verbos comuns, com Flesch acima de 20.",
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
            prose_sents = [s for s in sec.sentences if s.kind == "prose"]
            wc = sum(s.word_count for s in prose_sents)
            if wc < 35 or len(prose_sents) < 3:
                continue
            ease = flesch_ease(prose_sents)
            if ease < config.min_flesch:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=sec.line,
                        end_line=sec.end_line,
                        section=sec.title,
                        message=(
                            f'A seção "{sec.title}" é difícil de ler '
                            f"(Flesch {ease:.0f}; mínimo {config.min_flesch:.0f}, e maior é mais fácil)."
                        ),
                        suggestion="Encurte as frases e troque substantivos longos por verbos.",
                    )
                )
        return issues


class ClauseOverloadRule(BaseRule):
    meta = RuleMeta(
        id="RD005",
        name="clause-overload",
        category="readability",
        default_severity=Severity.INFO,
        description="Aponta frases com vírgulas, orações ou 'que' em excesso.",
        why="Muitas orações encaixadas obrigam o leitor a reler para achar o verbo principal.",
        example_bad="O método, que usa cache, embora funcione em testes pequenos, falha, contudo, quando a memória enche.",
        example_good="O método usa cache e funciona em testes pequenos, mas falha quando a memória enche.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        for s in doc.sentences:
            if s.word_count < 14:
                continue
            commas = len(_COMMA_RE.findall(s.text))
            semicolons = s.text.count(";")
            subords = len(_SUBORDINATOR_RE.findall(s.text))
            if (count := len(_QUE_RE.findall(s.text))) > config.max_que_per_sentence:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=s.line,
                        offset=s.start,
                        end_line=s.end_line,
                        section=s.section,
                        message=f"Excesso de 'que' ({count} na mesma frase).",
                        suggestion="Divida a frase ou troque orações com 'que' por adjetivos e infinitivos.",
                        excerpt=make_excerpt(s.text),
                    )
                )
            elif commas >= config.max_commas_per_sentence or (commas + semicolons >= 4 and subords >= 2):
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=s.line,
                        offset=s.start,
                        end_line=s.end_line,
                        section=s.section,
                        message=f"Orações demais na mesma frase ({commas} vírgulas, {subords} conectivos em {s.word_count} palavras).",
                        suggestion="Separe as orações em duas frases diretas.",
                        excerpt=make_excerpt(s.text),
                    )
                )
        return issues


class SemicolonChainingRule(BaseRule):
    meta = RuleMeta(
        id="RD006",
        name="semicolon-chaining",
        category="readability",
        default_severity=Severity.WARNING,
        description="Aponta frases emendadas com ponto e vírgula.",
        why="Emendar três orações com ponto e vírgula economiza espaço e dificulta a leitura.",
        example_bad="O método A achou 70%; o B achou 52%; a diferença não foi significativa.",
        example_good="O método A achou 70% e o B, 52%. A diferença não foi significativa.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        for s in doc.sentences:
            semicolons = s.text.count(";")
            if semicolons >= 2 or (semicolons == 1 and s.word_count > config.max_sentence_words + 6):
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=s.line,
                        offset=s.start,
                        end_line=s.end_line,
                        section=s.section,
                        message=f"Ponto e vírgula em excesso ({semicolons} em uma frase de {s.word_count} palavras).",
                        suggestion="Troque por ponto final, para que cada afirmação tenha sua frase.",
                        excerpt=make_excerpt(s.text),
                    )
                )
        return issues


def _has_nested_parens(text: str) -> bool:
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
            if depth >= 2:
                return True
        elif ch == ")" and depth > 0:
            depth -= 1
    return False


class ParentheticalOverloadRule(BaseRule):
    meta = RuleMeta(
        id="RD007",
        name="parenthetical-overload",
        category="readability",
        default_severity=Severity.WARNING,
        description="Aponta parênteses aninhados, acumulados ou com mais de 18 palavras. Citações não contam.",
        why="O parêntese longo interrompe a frase principal.",
        example_bad="O agente (em ambiente isolado com o modelo A (versão 2) e sem rede) editou os arquivos.",
        example_good="O agente editou os arquivos em um ambiente isolado. Usamos o modelo A, sem acesso à rede.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        for s in doc.sentences:
            if "(" not in s.text:
                continue
            nested = _has_nested_parens(s.text)
            groups = _PAREN_GROUP_RE.findall(s.text)
            longest_words = max((len(g.split()) for g in groups), default=0)
            if nested:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=s.line,
                        offset=s.start,
                        end_line=s.end_line,
                        section=s.section,
                        message="Parênteses dentro de parênteses.",
                        suggestion="Leve o detalhe interno para outra frase ou para uma nota.",
                        excerpt=make_excerpt(s.text),
                    )
                )
            elif longest_words >= 18:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=s.line,
                        offset=s.start,
                        end_line=s.end_line,
                        section=s.section,
                        message=f"Parêntese longo ({longest_words} palavras).",
                        suggestion="Leve o comentário para outra frase, para não interromper a principal.",
                        excerpt=make_excerpt(s.text),
                    )
                )
            elif len(groups) >= 4:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=s.line,
                        offset=s.start,
                        end_line=s.end_line,
                        section=s.section,
                        message=f"Parênteses demais ({len(groups)} na mesma frase).",
                        suggestion="Deixe no máximo um por frase, ou use uma tabela.",
                        excerpt=make_excerpt(s.text),
                    )
                )
        return issues


class StatDumpingRule(BaseRule):
    meta = RuleMeta(
        id="RD008",
        name="stat-dumping-in-prose",
        category="readability",
        default_severity=Severity.WARNING,
        description="Aponta frases com 6 ou mais valores numéricos.",
        why="Números demais em uma frase cansam. Use uma tabela e escreva a conclusão no texto.",
        example_bad="O método A fez 72% contra 51% no conjunto 1, 68% contra 44% no 2 e 61% contra 58% no 3.",
        example_good="O método A venceu nos três conjuntos (Tabela 1), com o maior ganho no segundo.",
    )

    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        issues: list[Issue] = []
        for s in doc.sentences:
            nums = _NUMBER_TOKEN_RE.findall(s.text)
            if len(nums) >= 6:
                issues.append(
                    Issue(
                        rule_id=self.meta.id,
                        severity=severity,
                        line=s.line,
                        offset=s.start,
                        end_line=s.end_line,
                        section=s.section,
                        message=f"Tabela dentro da frase: {len(nums)} números juntos.",
                        suggestion="Deixe os números em uma tabela e cite só os 1 ou 2 principais.",
                        excerpt=make_excerpt(s.text),
                    )
                )
        return issues
