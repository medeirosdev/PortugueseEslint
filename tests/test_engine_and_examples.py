"""Integration tests on the bundled examples."""

from pathlib import Path

from portugueseeslint.config import get_profile, load_config
from portugueseeslint.engine import lint_file

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def test_ai_slop_paper_fails_with_low_score_and_code_warning():
    report = lint_file(
        EXAMPLES / "artigo_com_cara_de_ia.tex",
        config=get_profile("academic-clear"),
        code_paths=[EXAMPLES / "sample_code"],
    )
    assert report.passed is False
    assert report.score < 45
    assert report.error_count >= 5

    rule_ids = {i.rule_id for i in report.issues}
    # Should detect AI clichés, openings, bold-lead lists, formulaic contrasts, ungrounded cite, and hallucinated code symbol
    for expected in ("AI001", "AI002", "ST001", "LX001", "LX003", "CG001"):
        assert expected in rule_ids, f"Expected {expected} to trigger on artigo_com_cara_de_ia.tex"


def test_human_academic_paper_passes_with_high_score():
    report = lint_file(
        EXAMPLES / "artigo_claro.tex",
        config=get_profile("academic-clear"),
        code_paths=[EXAMPLES / "sample_code"],
    )
    assert report.error_count == 0, f"Unexpected errors: {[i.to_dict() for i in report.issues]}"
    assert report.score >= 90
    assert report.passed is True
    assert report.code_symbols_matched >= 3


def test_yaml_config_loading_and_rule_overrides(tmp_path: Path):
    cfg_file = tmp_path / ".portugueseeslint.yml"
    cfg_file.write_text(
        """profile: academic-simple
min_score: 75
rules:
  AI001: off
  AI005: error
custom_banlist:
  "sinergia quântica": "apagar"
ignore_terms:
  - mitigar
""",
        encoding="utf-8",
    )
    cfg = load_config(config_path=cfg_file)
    assert cfg.profile == "academic-simple"
    assert cfg.min_score == 75
    assert cfg.is_rule_enabled("AI001") is False
    assert cfg.custom_banlist["sinergia quântica"] == "apagar"
    assert "mitigar" in cfg.ignore_terms


def test_readme_shows_the_current_results_of_the_examples(monkeypatch):
    import re

    from portugueseeslint.formatters import format_agent

    monkeypatch.chdir(ROOT)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for name in ("artigo_com_cara_de_ia.tex", "artigo_claro.tex"):
        report = lint_file(f"examples/{name}", config=get_profile("academic-clear"))
        row = re.search(rf"\[`{re.escape(name)}`\].*\*\*(\d+) / (\d+)\*\*", readme)
        assert row, f"{name} is missing from the README table"
        assert (int(row[1]), int(row[2])) == (report.ai_score, report.clarity_score)
    output = format_agent([lint_file("examples/artigo_com_cara_de_ia.tex", config=get_profile("academic-clear"))])
    for line in output.splitlines():
        if line.startswith(("RESULT:", "METRICS:")):
            assert line in readme, f"README is out of date: {line}"
