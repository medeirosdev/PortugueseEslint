"""Command-line interface for PortugueseEslint."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from pathlib import Path

from portugueseeslint import __version__
from portugueseeslint.baseline import Baseline, BaselineError, ChangedLines, write_baseline
from portugueseeslint.blueprints import BLUEPRINTS, get_blueprint
from portugueseeslint.config import PROFILES, ConfigError, LintConfig, load_config
from portugueseeslint.engine import filter_report, lint_file, lint_text
from portugueseeslint.fixes import fix_reports
from portugueseeslint.formatters import format_agent, format_github, format_json, format_terminal
from portugueseeslint.html_report import format_html
from portugueseeslint.models import LintReport
from portugueseeslint.parsers import extract_code_inventory
from portugueseeslint.rules import ALL_RULES, RULES_BY_ID
from portugueseeslint.scaffolding import ScaffoldError, scaffold_project
from portugueseeslint.source import SourceError


def _fail(message: str) -> int:
    print(f"Erro: {message}", file=sys.stderr)
    return 2


_LINTABLE_EXTS = {".tex", ".ltx", ".md", ".markdown", ".txt"}
_IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".claude", ".agents"}


def _collect_targets(raw_paths: list[str]) -> tuple[list[Path], set[Path]]:
    """Return the files to lint and, among them, those found by scanning a directory."""
    targets: dict[Path, None] = {}
    scanned: set[Path] = set()
    for item in raw_paths:
        p = Path(item)
        if not p.exists():
            raise FileNotFoundError(f"Caminho não encontrado: {item}")
        if not p.is_dir():
            targets[p] = None
            continue
        for child in sorted(p.rglob("*")):
            if any(part in _IGNORE_DIRS for part in child.relative_to(p).parts):
                continue
            if child.is_file() and child.suffix.lower() in _LINTABLE_EXTS and child not in targets:
                targets[child] = None
                scanned.add(child)
    return list(targets), scanned


def _lint_paths(args: argparse.Namespace, config_for: Callable[[Path], LintConfig]) -> list[LintReport]:
    targets, scanned = _collect_targets(args.paths)
    inventory = extract_code_inventory([Path(c) for c in args.code]) if args.code else None
    reports: list[LintReport] = []
    included: set[Path] = set()
    for target in targets:
        report = lint_file(
            target,
            doc_format=args.doc_format,
            config=config_for(target),
            code_inventory=inventory,
            follow_inputs=not args.no_follow,
        )
        included.update(Path(f.path).resolve() for f in report.files[1:])
        reports.append(report)

    # In a directory scan, chapters are reported once, through the file that \\input's them.
    result = []
    for target, report in zip(targets, reports):
        if target in scanned and target.resolve() in included:
            continue
        if target in scanned and report.is_empty:
            print(f"Ignorado {target}: nenhum texto em português encontrado", file=sys.stderr)
            continue
        result.append(report)
    return result


def _cmd_check(args: argparse.Namespace) -> int:
    if args.stdin and (args.fix or args.fix_dry_run or args.diff or args.baseline or args.write_baseline):
        return _fail("--stdin não pode ser usado com --fix, --diff ou opções de baseline.")
    if not args.stdin and not args.paths:
        return _fail("informe ao menos um arquivo ou pasta, ou use --stdin.")
    if args.write_baseline and (args.baseline or args.diff):
        return _fail("--write-baseline registra todos os problemas, então não pode ser usado com --baseline ou --diff.")
    for code_path in args.code or []:
        if not Path(code_path).exists():
            return _fail(f"caminho de --code não encontrado: {code_path}")

    configs: dict[Path, LintConfig] = {}

    def config_for(target: Path) -> LintConfig:
        directory = target.resolve().parent
        if directory not in configs:
            cfg = load_config(
                config_path=Path(args.config) if args.config else None,
                profile_override=args.profile,
                search_dir=directory,
            )
            if args.min_score is not None:
                cfg.min_score = args.min_score
            if args.min_ai_score is not None:
                cfg.min_ai_score = args.min_ai_score
            if args.min_clarity_score is not None:
                cfg.min_clarity_score = args.min_clarity_score
            if args.no_fail_on_errors:
                cfg.fail_on_errors = False
            configs[directory] = cfg
        return configs[directory]

    if args.stdin:
        reports = [
            lint_text(
                sys.stdin.read(),
                path=args.stdin_filename,
                doc_format=args.doc_format,
                config=config_for(Path(args.stdin_filename)),
                code_paths=[Path(c) for c in args.code or []] or None,
            )
        ]
    else:
        reports = _lint_paths(args, config_for)
        if not reports:
            return _fail("nenhum texto (.tex, .md, .txt) em português encontrado nos caminhos informados.")

    if args.write_baseline:
        total = write_baseline(Path(args.write_baseline), reports)
        print(f"{total} problema(s) registrado(s) em {args.write_baseline}")
        return 0

    def apply_filters() -> None:
        filters = []
        if args.baseline:
            filters.append(Baseline(Path(args.baseline)))
        if args.diff:
            filters.append(ChangedLines(args.diff))
        for report in reports:
            for active in filters:
                filter_report(report, lambda i, f=active, r=report: f.is_new(i, r), config_for(Path(report.path)))

    apply_filters()

    if args.fix or args.fix_dry_run:
        count, diff, warnings = fix_reports(reports, dry_run=args.fix_dry_run)
        for warning in warnings:
            print(f"Atenção: {warning}", file=sys.stderr)
        if args.fix_dry_run:
            print(diff, end="")
            print(f"{count} correção(ões) disponível(is); nenhum arquivo foi alterado.", file=sys.stderr)
            return 0
        print(f"{count} correção(ões) aplicada(s).", file=sys.stderr)
        if count:
            reports = _lint_paths(args, config_for)
            apply_filters()

    if args.format == "agent":
        output = format_agent(reports)
    elif args.format == "json":
        output = format_json(reports)
    elif args.format == "github":
        output = format_github(reports)
    elif args.format == "html":
        output = format_html(reports)
    else:
        use_color = False if args.no_color or args.output else None
        output = format_terminal(reports, show_sections=args.sections, use_color=use_color)

    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(output.rstrip("\n") + "\n", encoding="utf-8")
        print(f"Relatório salvo em {args.output}", file=sys.stderr)
    elif output:
        print(output)

    return 0 if all(r.passed for r in reports) else 1


def _cmd_hook(_args: argparse.Namespace) -> int:
    """Claude Code PostToolUse hook: exit code 2 sends stderr back to the agent."""
    try:
        payload = json.load(sys.stdin)
        file_path = Path(payload["tool_input"]["file_path"])
    except (ValueError, KeyError, TypeError):
        return 0
    if file_path.suffix.lower() not in {".tex", ".ltx"} or not file_path.is_file():
        return 0
    report = lint_file(file_path, config=load_config(search_dir=file_path.resolve().parent))
    if report.passed or report.is_empty:
        return 0
    print(format_agent([report]), file=sys.stderr)
    return 2


def _cmd_init(args: argparse.Namespace) -> int:
    target_dir = Path(args.dir).resolve()
    results = scaffold_project(
        project_dir=target_dir,
        profile=args.profile,
        with_claude_hook=args.claude_hook,
        force=args.force,
    )
    print(f"PortugueseEslint configurado em {target_dir} (perfil: {args.profile}):")
    for path_str, status in results:
        print(f"  - {path_str}: {status}")
    print("\nClaude CLI e Antigravity CLI passam a ler as regras automaticamente.")
    return 0


def _cmd_rules(args: argparse.Namespace) -> int:
    if args.id:
        rule_id = args.id.upper()
        rule = RULES_BY_ID.get(rule_id)
        if not rule:
            print(f"Regra desconhecida: {rule_id}", file=sys.stderr)
            return 2
        m = rule.meta
        print(f"{m.id} — {m.name} [{m.category}] (padrão: {m.default_severity.value})")
        print(f"Descrição: {m.description}")
        print(f"Motivo:    {m.why}")
        if m.example_bad:
            print(f"Ruim:      {m.example_bad}")
        if m.example_good:
            print(f"Bom:       {m.example_good}")
        return 0

    rules = ALL_RULES
    if args.category:
        rules = tuple(r for r in rules if r.meta.category == args.category)

    print(f"{'ID':<7} {'SEV':<8} {'CATEGORIA':<12} {'NOME':<28} DESCRIÇÃO")
    print("-" * 105)
    for r in rules:
        m = r.meta
        print(f"{m.id:<7} {m.default_severity.value:<8} {m.category:<12} {m.name:<28} {m.description}")
    print(f"\nTotal: {len(rules)} regras. Detalhes: portugueseeslint rules --id AI001")
    return 0


def _cmd_blueprint(args: argparse.Namespace) -> int:
    if not args.name:
        print("Modelos disponíveis:")
        for key, bp in BLUEPRINTS.items():
            print(f"  - {key:<18} {bp.title} ({bp.audience})")
        print("\nRun: portugueseeslint blueprint imrad          (guia de escrita)")
        print("     portugueseeslint blueprint imrad --latex  (modelo em LaTeX)")
        return 0

    try:
        bp = get_blueprint(args.name)
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2

    content = bp.latex_skeleton if args.latex else bp.guide_markdown
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding="utf-8")
        print(f"Modelo '{bp.key}' salvo em {out_path}")
    else:
        print(content)
    return 0


def _cmd_profiles(_args: argparse.Namespace) -> int:
    print("Perfis disponíveis:\n")
    for name, data in PROFILES.items():
        error_words = data["error_sentence_words"]
        error_note = f" (erro acima de {error_words})" if error_words else ""
        print(f"  {name}")
        print(
            f"    min_ai_score={data['min_ai_score']} | min_clarity_score={data['min_clarity_score']} | "
            f"max_sentence={data['max_sentence_words']}w"
            f"{error_note} | max_para={data['max_paragraph_words']}w | "
            f"min_flesch={data['min_flesch']} | min_rhythm_std={data['min_burstiness_std']} | "
            f"fala informal={'permitida' if data['allow_informal'] else 'apontada'}"
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="portugueseeslint",
        description="PortugueseEslint — Linter determinístico para português acadêmico claro.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"portugueseeslint {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    # check
    p_check = sub.add_parser("check", help="Verifica documentos em LaTeX, Markdown ou texto.")
    p_check.add_argument("paths", nargs="*", help="Arquivos ou pastas a verificar.")
    p_check.add_argument(
        "-p", "--profile", choices=sorted(PROFILES.keys()), default=None, help="Perfil de escrita."
    )
    p_check.add_argument(
        "--code",
        action="append",
        help="Código-fonte para conferir os símbolos citados no texto (pode repetir).",
    )
    p_check.add_argument("-c", "--config", help="Caminho do .portugueseeslint.yml ou .json.")
    p_check.add_argument(
        "-f",
        "--format",
        choices=("text", "agent", "json", "github", "html"),
        default="text",
        help="Formato da saída ('agent' é para Claude CLI e Antigravity CLI).",
    )
    p_check.add_argument("-o", "--output", metavar="FILE", help="Salva o relatório em um arquivo.")
    p_check.add_argument("--doc-format", choices=("latex", "markdown", "text"), default=None, help="Força o formato do documento.")
    p_check.add_argument("--min-score", type=int, default=None, help="Mínimo das duas notas (0-100).")
    p_check.add_argument("--min-ai-score", type=int, default=None, help="Mínimo da nota de padrões de IA (0-100).")
    p_check.add_argument("--min-clarity-score", type=int, default=None, help="Mínimo da nota de clareza (0-100).")
    p_check.add_argument("--no-fail-on-errors", action="store_true", help="Não reprova só por haver erros.")
    p_check.add_argument("--sections", action="store_true", help="Mostra as métricas de cada seção.")
    p_check.add_argument("--no-color", action="store_true", help="Desliga as cores.")
    p_check.add_argument("--stdin", action="store_true", help="Lê o documento da entrada padrão.")
    p_check.add_argument("--stdin-filename", default="<stdin>", help="Nome de arquivo usado com --stdin.")
    p_check.add_argument("--fix", action="store_true", help="Aplica as correções seguras e verifica de novo.")
    p_check.add_argument("--fix-dry-run", action="store_true", help="Mostra as mudanças de --fix sem aplicar.")
    p_check.add_argument("--baseline", metavar="FILE", help="Oculta os problemas registrados neste arquivo.")
    p_check.add_argument("--write-baseline", metavar="FILE", help="Registra os problemas atuais como baseline.")
    p_check.add_argument("--diff", metavar="REF", help="Mostra só problemas em linhas alteradas desde esta referência do git.")
    p_check.add_argument("--no-follow", action="store_true", help="Não lê os arquivos de \\input e \\include.")
    p_check.set_defaults(func=_cmd_check)

    # hook
    p_hook = sub.add_parser("hook", help="Uso interno: hook PostToolUse do Claude Code.")
    p_hook.set_defaults(func=_cmd_hook)

    # init
    p_init = sub.add_parser(
        "init", help="Cria .portugueseeslint.yml, CLAUDE.md, AGENTS.md e as skills no projeto."
    )
    p_init.add_argument("--dir", default=".", help="Pasta do projeto (padrão: a atual).")
    p_init.add_argument(
        "-p", "--profile", choices=sorted(PROFILES.keys()), default="academic-clear", help="Perfil padrão."
    )
    p_init.add_argument(
        "--claude-hook",
        action="store_true",
        help="Registra também o hook que verifica cada .tex editado no Claude Code.",
    )
    p_init.add_argument("--force", action="store_true", help="Sobrescreve os arquivos existentes do PortugueseEslint.")
    p_init.set_defaults(func=_cmd_init)

    # rules
    p_rules = sub.add_parser("rules", help="Lista as regras ou detalha uma delas.")
    p_rules.add_argument(
        "--category",
        choices=("lexical", "structural", "readability", "latex", "section", "code"),
        help="Filtra por categoria.",
    )
    p_rules.add_argument("--id", help="Detalha uma regra pelo ID (por exemplo, AI001).")
    p_rules.set_defaults(func=_cmd_rules)

    # blueprint
    p_bp = sub.add_parser("blueprint", help="Mostra guias de estrutura e modelos em LaTeX.")
    p_bp.add_argument("name", nargs="?", help="Nome do modelo (omita para listar).")
    p_bp.add_argument("--latex", action="store_true", help="Mostra o modelo em LaTeX em vez do guia.")
    p_bp.add_argument("-o", "--output", help="Salva em um arquivo.")
    p_bp.set_defaults(func=_cmd_blueprint)

    # profiles
    p_prof = sub.add_parser("profiles", help="Mostra os perfis e seus limites.")
    p_prof.set_defaults(func=_cmd_profiles)

    return parser


def _tolerate_narrow_console() -> None:
    """Print "?" for characters the console cannot show, such as an emoji on a Windows cp1252 pipe."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def main(argv: list[str] | None = None) -> int:
    _tolerate_narrow_console()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ConfigError, SourceError, BaselineError, ScaffoldError, OSError) as exc:
        return _fail(str(exc))


if __name__ == "__main__":
    sys.exit(main())
