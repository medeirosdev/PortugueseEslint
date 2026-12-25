"""Output formatters: human terminal (ANSI), agent-friendly, JSON, and GitHub Actions."""

from __future__ import annotations

import json
import sys

from portugueseeslint.fixes import fixable_count
from portugueseeslint.models import LintReport, Severity


class _Ansi:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    CYAN = "\033[36m"
    GRAY = "\033[90m"


def _c(text: str, code: str, enabled: bool) -> str:
    return f"{code}{text}{_Ansi.RESET}" if enabled else text


def _hidden_note(report: LintReport) -> str:
    parts = []
    if report.suppressed_count:
        parts.append(f"{report.suppressed_count} silenciados por comentários")
    if report.filtered_count:
        parts.append(f"{report.filtered_count} ocultos por --baseline/--diff")
    return ", ".join(parts)


def _score(score: int, threshold: int, color: bool) -> str:
    code = _Ansi.GREEN if score >= threshold else _Ansi.RED
    return _c(f"{score}/100", _Ansi.BOLD + code, color) + f" (mín. {threshold})"


def format_terminal(
    reports: list[LintReport],
    show_sections: bool = False,
    use_color: bool | None = None,
) -> str:
    color = sys.stdout.isatty() if use_color is None else use_color
    blocks: list[str] = []

    for r in reports:
        lines: list[str] = []
        status_raw = "PASS" if r.passed else "FAIL"
        status_col = _Ansi.GREEN if r.passed else _Ansi.RED
        badge = _c(f"[{status_raw}]", _Ansi.BOLD + status_col, color)
        header = (
            f"{badge} {_c(r.path, _Ansi.BOLD, color)} "
            f"— Padrões de IA: {_score(r.ai_score, r.ai_threshold, color)}, "
            f"Clareza: {_score(r.clarity_score, r.clarity_threshold, color)} (perfil: {r.profile})"
        )
        lines.append(header)

        metrics = (
            f"  Palavras: {r.word_count} | Frases: {r.sentence_count} | "
            f"Média: {r.avg_sentence_length:.1f} palavras | Desvio: {r.sentence_length_std:.1f} | "
            f"Flesch: {r.flesch:.0f}"
        )
        if r.code_files_checked > 0:
            metrics += f" | Arquivos de código: {r.code_files_checked} (símbolos encontrados: {r.code_symbols_matched})"
        lines.append(_c(metrics, _Ansi.DIM, color))

        counts = (
            f"  Problemas: {r.error_count} erro(s), {r.warning_count} aviso(s), {r.info_count} nota(s)"
        )
        if fixable := fixable_count(r.issues):
            counts += f" ({fixable} corrigíveis com --fix)"
        if hidden := _hidden_note(r):
            counts += f" | {hidden}"
        lines.append(_c(counts, _Ansi.DIM, color))
        for warning in r.warnings:
            lines.append(_c(f"  Atenção: {warning}", _Ansi.YELLOW, color))

        if show_sections and r.section_stats:
            lines.append("")
            lines.append(_c("  Seções:", _Ansi.BOLD, color))
            for sec in r.section_stats:
                lines.append(
                    f"    - {sec.title} [{sec.kind}]: {sec.word_count} palavras, "
                    f"{sec.sentence_count} frases, média {sec.avg_sentence_length:.1f} "
                    f"(desvio {sec.sentence_length_std:.1f}), Flesch {sec.flesch:.0f}, "
                    f"{sec.issue_count} problema(s)"
                )

        if r.issues:
            lines.append("")
            for issue in r.issues:
                sev_color = {
                    Severity.ERROR: _Ansi.RED,
                    Severity.WARNING: _Ansi.YELLOW,
                    Severity.INFO: _Ansi.CYAN,
                }[issue.severity]
                loc = f"{issue.path or r.path}:{issue.line}" + (f":{issue.column}" if issue.column else "")
                sev_tag = _c(f"{issue.severity.value.upper():7s}", _Ansi.BOLD + sev_color, color)
                rule_tag = _c(f"[{issue.rule_id}]", _Ansi.BOLD + _Ansi.BLUE, color)
                lines.append(f"  {loc:<24} {sev_tag} {rule_tag} {issue.message}")
                if issue.suggestion:
                    lines.append(f"    {_c('correção:', _Ansi.GREEN, color)} {issue.suggestion}")
                if issue.excerpt:
                    lines.append(f"    {_c('trecho:', _Ansi.GRAY, color)} {_c(issue.excerpt, _Ansi.GRAY, color)}")
        elif not r.is_empty:
            lines.append(_c("  Nenhum problema de clareza ou padrão de IA encontrado.", _Ansi.GREEN, color))

        blocks.append("\n".join(lines))

    return "\n\n".join(blocks)


def format_agent(reports: list[LintReport]) -> str:
    """Compact, deterministic output tailored for Claude CLI and Antigravity CLI feedback loops."""
    blocks: list[str] = []
    for r in reports:
        status = "PASS" if r.passed else "FAIL"
        lines = [
            (
                f"RESULT: {status} | FILE: {r.path} | AI_PATTERNS: {r.ai_score}/100 (min {r.ai_threshold}) | "
                f"CLARITY: {r.clarity_score}/100 (min {r.clarity_threshold}) | PROFILE: {r.profile}"
            ),
            (
                f"METRICS: words={r.word_count} sentences={r.sentence_count} "
                f"avg_len={r.avg_sentence_length:.1f} rhythm_std={r.sentence_length_std:.1f} "
                f"flesch={r.flesch:.1f} errors={r.error_count} warnings={r.warning_count} info={r.info_count}"
            ),
        ]
        lines.extend(f"WARNING: {warning}" for warning in r.warnings)
        if hidden := _hidden_note(r):
            lines.append(f"HIDDEN: {hidden}")
        if not r.issues:
            lines.append("ISSUES: none")
        else:
            lines.append("ISSUES:")
            for issue in r.issues:
                fix_part = f" | FIX: {issue.suggestion}" if issue.suggestion else ""
                sec_part = f" ({issue.section})" if issue.section else ""
                lines.append(
                    f"- {issue.path or r.path}:{issue.line} [{issue.severity.value.upper()}] [{issue.rule_id}]{sec_part} "
                    f"{issue.message}{fix_part}"
                )
        if r.is_empty:
            lines.append("NEXT_ACTION: Nenhum texto em português encontrado. Confira o caminho ou force o formato com --doc-format.")
        elif not r.passed:
            lines.append(
                f"NEXT_ACTION: Corrija todos os ERROR e depois reduza os WARNING até AI_PATTERNS >= {r.ai_threshold}, "
                f"CLARITY >= {r.clarity_threshold}, e errors=0. Rode `portugueseeslint check` de novo para conferir."
            )
        blocks.append("\n".join(lines))
    return "\n---\n".join(blocks)


def format_json(reports: list[LintReport]) -> str:
    if len(reports) == 1:
        return json.dumps(reports[0].to_dict(), indent=2, ensure_ascii=False)
    payload = {
        "passed": all(r.passed for r in reports),
        "total_files": len(reports),
        "average_score": round(sum(r.score for r in reports) / max(1, len(reports)), 1),
        "reports": [r.to_dict() for r in reports],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def _gh_data(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _gh_property(text: str) -> str:
    return _gh_data(text).replace(":", "%3A").replace(",", "%2C")


def format_github(reports: list[LintReport]) -> str:
    """GitHub Actions workflow annotations."""
    lines: list[str] = []
    for r in reports:
        for issue in r.issues:
            level = {
                Severity.ERROR: "error",
                Severity.WARNING: "warning",
                Severity.INFO: "notice",
            }[issue.severity]
            msg = f"[{issue.rule_id}] {issue.message}"
            if issue.suggestion:
                msg += f" ({issue.suggestion})"
            where = f"file={_gh_property(issue.path or r.path)},line={issue.line}"
            if issue.end_line and issue.end_line > issue.line:
                where += f",endLine={issue.end_line}"
            elif issue.column:
                where += f",col={issue.column}"
            lines.append(f"::{level} {where}::{_gh_data(msg)}")
        lines.extend(f"::warning::{_gh_data(warning)}" for warning in r.warnings)
        if not r.passed and not r.error_count:
            summary = (
                f"Notas do PortugueseEslint abaixo do mínimo: padrões de IA {r.ai_score}/{r.ai_threshold}, "
                f"clareza {r.clarity_score}/{r.clarity_threshold}"
            )
            lines.append(f"::error file={_gh_property(r.path)}::{_gh_data(summary)}")
    return "\n".join(lines)
