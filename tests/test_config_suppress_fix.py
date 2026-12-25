"""Tests for configuration checks, suppression comments, baselines, --diff and --fix."""

import subprocess
from pathlib import Path

import pytest

from portugueseeslint.cli import main
from portugueseeslint.config import ConfigError, load_config
from portugueseeslint.engine import lint_text


def _load(tmp_path: Path, text: str):
    path = tmp_path / ".portugueseeslint.yml"
    path.write_text(text, encoding="utf-8")
    return load_config(path)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("profile: academic-cler", "você quis dizer 'academic-clear'"),
        ("rules:\n  AI001: erorr", "você quis dizer 'error'"),
        ("rules:\n  ZZ999: off", "regra desconhecida 'ZZ999'"),
        ("max_sentense_words: 3", "você quis dizer 'max_sentence_words'"),
        ("min_score: high", "deve ser um número não negativo"),
        ("fail_on_errors: 1", "deve ser true ou false"),
        ("ignore_terms:\n  a: b", "deve ser uma lista"),
        ("just text", "linha 1"),
        ("min_score: 1\nmin_score: 2", "chave repetida"),
    ],
)
def test_invalid_config_is_rejected(tmp_path: Path, text, message):
    with pytest.raises(ConfigError, match=message):
        _load(tmp_path, text)


def test_config_errors_exit_cleanly(tmp_path: Path, capsys):
    (tmp_path / ".portugueseeslint.yml").write_text("profile: nope\n", encoding="utf-8")
    (tmp_path / "a.md").write_text("Text.\n", encoding="utf-8")
    assert main(["check", str(tmp_path / "a.md")]) == 2
    assert "perfil desconhecido 'nope'" in capsys.readouterr().err


def test_yaml_quotes_and_comments(tmp_path: Path):
    cfg = _load(
        tmp_path,
        'custom_banlist:  # ours\n  "C# magic: v2": "plain # code"\n  don\'t care: ignore # why\n'
        'ignore_terms: ["a, b", c]\nrules:\n  # nothing yet\n',
    )
    assert cfg.custom_banlist == {"c# magic: v2": "plain # code", "don't care": "ignore"}
    assert cfg.ignore_terms == {"a, b", "c"}


def test_config_inside_the_checked_directory_applies(tmp_path: Path, capsys):
    (tmp_path / ".portugueseeslint.yml").write_text("rules:\n  AI001: off\n", encoding="utf-8")
    (tmp_path / "a.md").write_text("É um divisor de águas.\n", encoding="utf-8")
    assert main(["check", str(tmp_path)]) == 0


def test_banlist_works_without_ai001(tmp_path: Path):
    cfg = _load(tmp_path, 'rules:\n  AI001: off\ncustom_banlist:\n  "caixa mágica": modelo\n')
    report = lint_text("É um divisor de águas na caixa mágica.", config=cfg)
    assert [(i.rule_id, i.match) for i in report.issues] == [("CB001", "caixa mágica")]
    cfg = _load(tmp_path, "custom_banlist:\n  divisor de águas: marco\n")
    assert [i.rule_id for i in lint_text("É um divisor de águas.", config=cfg).issues] == ["CB001"]


# -- suppression ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("source", "fmt", "remaining"),
    [
        ("% portugueseeslint-disable-next-line AI001 -- quote\nÉ um divisor de águas.\nÉ um divisor de águas.", "latex", [3]),
        ("É um divisor de águas. % portugueseeslint-disable-line\nÉ um divisor de águas.", "latex", [2]),
        ("% portugueseeslint-disable AI001\nDivisor de águas.\n% portugueseeslint-enable AI001\nDivisor de águas.", "latex", [4]),
        ("% portugueseeslint-disable\nDivisor de águas.\n% portugueseeslint-enable AI001\nDivisor de águas.", "latex", [4]),
        ("% portugueseeslint-disable-next-line AI005\nÉ um divisor de águas.", "latex", [2]),
        ("% portugueseeslint-disable-next-line AI999\nÉ um divisor de águas.", "latex", [2]),
        ("<!-- portugueseeslint-disable-next-line AI001 -->\nÉ um divisor de águas.\nÉ um divisor de águas.", "markdown", [3]),
        ("```\n<!-- portugueseeslint-disable -->\n```\nÉ um divisor de águas.", "markdown", [4]),
    ],
)
def test_suppression_comments(source, fmt, remaining):
    report = lint_text(source, doc_format=fmt)
    assert [i.line for i in report.issues if i.rule_id == "AI001"] == remaining


def test_unknown_rule_in_suppression_warns():
    report = lint_text("% portugueseeslint-disable-next-line AI999\nTestamos isso.", doc_format="latex")
    assert "AI999" in report.warnings[0]


def test_suppression_in_a_chapter_does_not_leak(tmp_path: Path, capsys):
    (tmp_path / "a.tex").write_text("% portugueseeslint-disable\nÉ um divisor de águas.\n", encoding="utf-8")
    (tmp_path / "main.tex").write_text("\\input{a}\nÉ um divisor de águas.\n", encoding="utf-8")
    assert main(["check", str(tmp_path / "main.tex"), "--format", "agent"]) == 1
    out = capsys.readouterr().out
    assert "main.tex:2 [ERROR] [AI001]" in out
    assert "a.tex:2" not in out
    assert "1 silenciados" in out


# -- baseline and diff ----------------------------------------------------------------------------


def test_baseline_hides_known_issues_only(tmp_path: Path, capsys):
    paper, baseline = tmp_path / "a.md", tmp_path / "base.json"
    paper.write_text("É um divisor de águas.\n", encoding="utf-8")
    assert main(["check", str(paper), "--write-baseline", str(baseline)]) == 0
    assert main(["check", str(paper), "--baseline", str(baseline)]) == 0
    paper.write_text("Novo texto aqui.\n\nÉ um divisor de águas.\n\nÉ um divisor de águas.\n", encoding="utf-8")
    capsys.readouterr()
    assert main(["check", str(paper), "--baseline", str(baseline), "--format", "agent"]) == 1
    out = capsys.readouterr().out
    assert out.count("[AI001]") == 1
    assert "1 ocultos" in out


def test_bad_baseline_is_an_error(tmp_path: Path, capsys):
    (tmp_path / "a.md").write_text("Texto aqui.\n", encoding="utf-8")
    (tmp_path / "b.json").write_text("[]", encoding="utf-8")
    assert main(["check", str(tmp_path / "a.md"), "--baseline", str(tmp_path / "b.json")]) == 2
    assert main(["check", str(tmp_path / "a.md"), "--baseline", str(tmp_path / "gone.json")]) == 2


def test_diff_reports_changed_lines_only(tmp_path: Path, capsys):
    def git(*args: str) -> None:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "-C", str(tmp_path), *identity, *args], check=True, capture_output=True)

    paper = tmp_path / "a.md"
    paper.write_text("É um divisor de águas.\n\nTexto simples.\n", encoding="utf-8")
    git("init")
    git("add", ".")
    git("commit", "-m", "x")
    assert main(["check", str(paper), "--diff", "HEAD"]) == 0
    paper.write_text("É um divisor de águas.\n\nÉ outro divisor de águas.\n", encoding="utf-8")
    (tmp_path / "new.md").write_text("É um divisor de águas.\n", encoding="utf-8")
    capsys.readouterr()
    assert main(["check", str(tmp_path), "--diff", "HEAD", "--format", "agent"]) == 1
    out = capsys.readouterr().out
    assert "a.md:3 " in out
    assert "a.md:1 " not in out
    assert "new.md:1 " in out
    assert main(["check", str(paper), "--diff", "no-such-ref"]) == 2


# -- fix ------------------------------------------------------------------------------------------


def _fix(tmp_path: Path, text: str, name: str = "a.tex") -> str:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    main(["check", str(path), "--fix"])
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("Falhou devido ao fato\nde que a fila encheu.", "Falhou porque a fila encheu."),
        ("Devido ao fato de que falha, paramos.", "Porque falha, paramos."),
        ("Devido ao fato de o cache falhar, paramos.", "Devido ao fato de o cache falhar, paramos."),
        ("Vale ressaltar que a latência subiu.", "A latência subiu."),
        ("É importante destacar que a latência subiu.", "A latência subiu."),
        ("Vale ressaltar que realizamos a análise dos dados.", "Analisamos os dados."),
        ("Cabe destacar que pra testar basta rodar.", "Para testar basta rodar."),
        ("Vale ressaltar que $x$ subiu.", "Vale ressaltar que $x$ subiu."),
        ("O teste, com o intuito de avaliar o cache, parou.", "O teste, para avaliar o cache, parou."),
        ("Agiu com o intuito de fraude.", "Agiu com o intuito de fraude."),
        ("Realizamos a análise dos dados.", "Analisamos os dados."),
        ("O grupo realizou uma avaliação das filas.", "O grupo avaliou as filas."),
        ("Realizamos a análise de variância.", "Realizamos a análise de variância."),
        ("Isso elucidou o caso.", "Isso esclareceu o caso."),
        ("Vamos estar enviando os dados amanhã.", "Vamos enviar os dados amanhã."),
        ("O grupo deverá estar recebendo o resultado.", "O grupo deverá receber o resultado."),
        ("Ela irá estar conduzindo o teste.", "Ela irá conduzir o teste."),
        ("Foi \\emph{elucidada} a causa.", "Foi \\emph{esclarecida} a causa."),
        ("Disseram ``pra ganhar tempo'' ontem.", "Disseram ``pra ganhar tempo'' ontem."),
        ("Em \\textbf{virtude} do fato de que falhou, paramos.", "Em \\textbf{virtude} do fato de que falhou, paramos."),
        ("Um ponto **forte** aqui.", "Um ponto \\textbf{forte} aqui."),
        ("Destarte, paramos. % portugueseeslint-disable-line", "Destarte, paramos. % portugueseeslint-disable-line"),
        ("% Destarte, paramos.\nDivisor de águas.", "% Destarte, paramos.\nDivisor de águas."),
    ],
)
def test_fix_changes_only_what_is_safe(tmp_path: Path, before, after):
    assert _fix(tmp_path, before) == after


def test_fix_reaches_input_files_and_keeps_file_format(tmp_path: Path):
    child = tmp_path / "a.tex"
    child.write_bytes("No café:\r\npra testar.\r\n".encode("cp1252"))
    _fix(tmp_path, "Início. \\input{a} Isso pra testar.\n", "main.tex")
    assert child.read_bytes() == "No café:\r\npara testar.\r\n".encode("cp1252")
    assert (tmp_path / "main.tex").read_text(encoding="utf-8") == "Início. \\input{a} Isso para testar.\n"


def test_fix_dry_run_leaves_files_alone(tmp_path: Path, capsys):
    path = tmp_path / "a.md"
    path.write_text("Isso pra testar.\n", encoding="utf-8")
    assert main(["check", str(path), "--fix-dry-run"]) == 0
    assert "+Isso para testar." in capsys.readouterr().out
    assert path.read_text(encoding="utf-8") == "Isso pra testar.\n"
