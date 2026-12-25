"""Testes das regras do PortugueseEslint."""

from pathlib import Path

import pytest

from portugueseeslint.config import get_profile
from portugueseeslint.engine import lint_text
from portugueseeslint.rules import ALL_RULES


def _ids(text: str, fmt: str = "latex", profile: str = "academic-clear", code_paths=None) -> set[str]:
    report = lint_text(text, doc_format=fmt, config=get_profile(profile), code_paths=code_paths)
    return {i.rule_id for i in report.issues}


def test_registry_has_all_34_rules():
    assert len(ALL_RULES) == 34


@pytest.mark.parametrize("rule", ALL_RULES, ids=lambda r: r.meta.id)
def test_every_rule_documents_itself_in_portuguese(rule):
    meta = rule.meta
    assert all((meta.description, meta.why, meta.example_bad, meta.example_good))
    assert not {"the", "with", "and"} & set(f"{meta.description} {meta.why}".lower().split())


@pytest.mark.parametrize(
    ("rule", "text"),
    [
        ("AI001", "Este estudo mergulha em uma rica tapeçaria de métodos."),
        ("AI001", "O método foi um verdadeiro divisor de águas."),
        ("AI002", "Em um mundo cada vez mais conectado, o cache importa."),
        ("AI002", "Desde os primórdios da humanidade, o cache importa."),
        ("AI003", "Vale ressaltar que a latência subiu."),
        ("AI003", "Destaca-se também que a latência subiu."),
        ("AI003", "Parou devido ao fato de a fila encher."),
        ("AI003", "Vamos estar enviando os dados."),
        ("AI004", "Foi realizada a análise dos dados."),
        ("AI004", "Realizou-se o teste e fizemos a coleta de dados."),
        ("AI004", "O grupo levou em consideração o custo."),
        ("AI005", "Destarte, o supracitado método funciona."),
        ("AI005", "Isso ensejou outra pesquisa."),
        ("AI006", "O modelo reduz drasticamente o erro."),
        ("AC001", "Isso serve pra reduzir o erro."),
        ("AC001", "A gente mediu o erro."),
        ("ST001", "Não é apenas um cache mais rápido, é uma nova forma de servir."),
        ("ST002", "O sistema é robusto, escalável e eficiente."),
        ("ST002", "As redes são robustas, escaláveis e eficientes."),
        ("ST003", "O nó --- isolado --- guarda pacotes --- até o fim --- da carga."),
        ("ST004", "Além disso, testamos a CPU. Ademais, medimos o disco."),
        (
            "ST005",
            "Os dados foram coletados. As variáveis foram extraídas. Utilizou-se o teste t. O modelo foi treinado.",
        ),
        ("ST006", "Em suma, este estudo abre novos caminhos para futuras pesquisas."),
        ("RD005", "O método que usamos mostra que o cache que cresce faz que a fila que espera pare, o que ajuda."),
        ("RD006", "O método A achou 70\\%; o B achou 50\\%; a diferença não foi significativa."),
        ("RD007", "O agente (no modelo A (versão 2) sem rede) editou os arquivos."),
        ("RD008", "O método A fez 72\\% e 51\\% no conjunto 1, 68\\% e 44\\% no 2, e 61\\% no 3."),
        ("LX003", "Estudos recentes mostram que o cache reduz a latência."),
        ("LX003", "Diversos autores apontam que o cache reduz a latência."),
        ("LX004", "Temos um escalonador **novo**."),
        ("LX004", 'Temos um cache "rápido".'),
    ],
)
def test_rule_fires(rule, text):
    assert rule in _ids(rf"\section{{Conclusão}} {text}")


@pytest.mark.parametrize(
    "text",
    [
        "A análise de variância foi realizada com os dados.",
        "Realizamos a análise de variância.",
        "O navio foi ao mar. A média foi de 3,14, 2,71 e 1,41.",
        "Não só o custo caiu, mas também o tempo.",
        "Trata-se de um método comum.",
        "A comissão pagou o pró-labore e o pro labore.",
        "Tão logo o teste acabou, paramos.",
        "O entrevistado disse: ``a gente fez isso pra ajudar''.",
        "Segundo Silva e Souza (2010), o cache cresce (LIMA; PRADO, 2012, p. 3; COSTA, 2015).",
    ],
)
def test_ordinary_portuguese_is_not_flagged(text):
    assert not _ids(text), text


def test_ignore_terms_accept_the_lemma_and_the_exact_form():
    for term in ("mitigar", "mitigou"):
        config = get_profile("academic-clear")
        config.ignore_terms.add(term)
        assert not lint_text("O método mitigou o erro.", config=config).issues


def test_long_sentences_and_paragraphs():
    long_sentence = "O controle " + "lê cada fila e " * 8 + "para."
    assert "RD001" in _ids(long_sentence, profile="academic-simple")
    assert "RD001" in _ids("A " + "fila e " * 48 + "o cache param.")
    wall = " ".join(f"O teste {i} mediu a latência da fila em {10 + i} ms no nó principal." for i in range(20))
    assert "RD003" in _ids(rf"\section{{Corpo}} {wall}")


def test_uniform_rhythm_and_reading_ease():
    uniform = " ".join(f"O nó {i} lê dezesseis itens curtos da fila local antes de abrir cada novo lote de dados." for i in range(6))
    assert "RD002" in _ids(uniform)
    dense = (
        "A institucionalização da interdisciplinaridade epistemológica caracteriza multidimensionalmente organizações "
        "governamentais descentralizadas. A operacionalização metodológica internacionalizada desenvolve "
        "responsabilidades administrativas interdependentes. Aproximadamente, transformações socioeconômicas "
        "contemporâneas condicionam profissionalizações universitárias heterogêneas. "
        "Consequentemente, vulnerabilidades macroeconômicas internacionais comprometem desenvolvimentos regionais. "
        "Paralelamente, descontinuidades administrativas fragilizam implementações intergovernamentais."
    )
    assert "RD004" in _ids(dense)


def test_lists():
    item = r"\item \textbf{Caso A:} O texto."
    for env, count, flagged in (("itemize", 2, True), ("description", 3, False), ("enumerate", 2, False), ("enumerate", 3, True)):
        source = rf"\begin{{{env}}}" + "\n" + (item + "\n") * count + rf"\end{{{env}}}"
        assert ("LX001" in _ids(source)) is flagged, (env, count)
    long_item = r"\item Este item longo descreve um conjunto completo de escolhas de projeto em toda a linha de treino." + "\n"
    assert "LX002" in _ids("Texto curto aqui.\n\\begin{itemize}\n" + long_item * 5 + "\\end{itemize}")


def test_abstract_rules():
    body = "O lote fixo aumenta a latência em cargas irregulares. O controle ajusta o tamanho a cada rodada. " * 7
    assert "SC001" not in _ids(rf"\begin{{resumo}}{body}\end{{resumo}}")
    assert "SC001" in _ids(rf"\begin{{resumo}}{body} Ver \cite{{silva2023}}.\end{{resumo}}")
    assert "SC001" in _ids(rf"\begin{{resumo}}{body * 3}\end{{resumo}}")
    assert "SC001" not in _ids(rf"\begin{{resumo}}{body * 3}\end{{resumo}}", profile="thesis")
    echo = (
        "O lote fixo força o servidor a criar picos severos de latência sob cargas irregulares. O controle ajusta "
        "tamanhos usando latência medida, recuo exponencial e descarte de itens antigos em três traços sintéticos."
    )
    assert "SC002" in _ids(rf"\begin{{abstract}}{echo}\end{{abstract}} \section{{Considerações finais}} {echo}")


def test_code_grounding(tmp_path: Path):
    code = tmp_path / "scheduler.py"
    code.write_text("class RealScheduler:\n    def adjust_window(self, x):\n        return x\n", encoding="utf-8")
    assert "CG001" in _ids(r"Chamamos \texttt{passo\_falso()} no \texttt{RealScheduler}.", code_paths=[code])
    assert "CG001" not in _ids(r"Chamamos \texttt{adjust\_window()} no \texttt{RealScheduler}.", code_paths=[code])
