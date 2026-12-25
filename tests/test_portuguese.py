"""Testes do que é próprio do português: sílabas, frases, idioma, citações ABNT e abnTeX2."""

from pathlib import Path

import pytest

from portugueseeslint.engine import lint_file, lint_text
from portugueseeslint.parsers import parse_document
from portugueseeslint.parsers.common import classify_section_kind, count_syllables, flesch_ease, is_foreign


@pytest.mark.parametrize(
    ("word", "syllables"),
    [
        ("são", 1), ("pai", 1), ("põe", 1), ("os", 1), ("muito", 2), ("quando", 2), ("questão", 2), ("água", 2),
        ("série", 2), ("maior", 2), ("cair", 2), ("juiz", 2), ("rio", 2), ("história", 3), ("ciência", 3),
        ("saúde", 3), ("rainha", 3), ("ideia", 3), ("ainda", 3), ("teoria", 4), ("nacional", 4), ("situação", 4),
        ("análise", 4), ("avaliações", 5), ("inteligência", 5), ("metodologia", 6),
    ],
)  # fmt: skip
def test_syllables(word, syllables):
    assert count_syllables(word) == syllables


def test_flesch_ranks_easy_text_above_dense_text():
    easy = parse_document("O gato viu a casa. Ele entrou e dormiu.", doc_format="text").sentences
    dense = parse_document("A institucionalização da interdisciplinaridade caracteriza organizações.", doc_format="text").sentences
    assert flesch_ease(easy) > 75 > 25 > flesch_ease(dense)


@pytest.mark.parametrize(
    ("text", "count"),
    [
        ("Veja a Fig. 2, p. ex., do Dr. Silva et al. sobre 3,14 ms. Outra frase.", 2),
        ("O navio foi ao mar. Depois voltou.", 2),
        ("Saiu em 12 mar. 2018 no v. 3, n. 2, p. 12. Outra frase.", 2),
        ("Usou caneta, papel etc. e saiu.", 1),
        ("Usou caneta, papel etc. Outra frase.", 2),
        ("Isso ocorreu em 300 a.C. na Grécia.", 1),
    ],
)
def test_sentence_boundaries(text, count):
    assert len(parse_document(text, doc_format="text").sentences) == count


def test_accented_words_count_as_one_word():
    (sentence,) = parse_document("A avaliação não é fácil.", doc_format="text").sentences
    assert sentence.words == ["A", "avaliação", "não", "é", "fácil"]


@pytest.mark.parametrize(
    "citation",
    ["(SILVA, 2010)", "(SILVA; SOUZA, 2010, p. 3)", "(Silva et al., 2010a)", "(BRASIL, 1988, art. 5)", "(IBGE, [2010])"],
)
def test_author_date_citations_leave_the_text(citation):
    (sentence,) = parse_document(f"Estudos recentes mostram ganhos {citation}.", doc_format="text").sentences
    assert sentence.has_citation
    assert sentence.text == "Estudos recentes mostram ganhos."


def test_ordinary_parentheses_are_not_citations():
    text = "O preço (em reais, 2010 a 2015) e a taxa (R$ 3,50) subiram."
    (sentence,) = parse_document(text, doc_format="text").sentences
    assert "(R$ 3,50)" in sentence.text


def test_passages_in_other_languages_are_skipped():
    assert is_foreign("The results of this work are shown in the table".split())
    assert is_foreign("Los resultados de este trabajo se muestran en la tabla".split())
    assert not is_foreign("Os resultados deste trabalho estão na tabela de dados".split())
    assert not is_foreign("Usamos o framework TensorFlow com o dataset Common Crawl".split())
    md = "# Resumo\n\nO texto fica aqui.\n\n# Abstract\n\nThe results of this work are shown in the first table.\n"
    assert [s.text for s in parse_document(md, doc_format="markdown").sentences] == ["O texto fica aqui."]


def test_references_and_quotations_are_skipped():
    md = "O texto fica aqui.\n\n> A gente fez isso pra ajudar.\n\n## Referências\n\nSILVA, J. Um livro sobre a rede. São Paulo, 2010.\n"
    assert [s.text for s in parse_document(md, doc_format="markdown").sentences] == ["O texto fica aqui."]


@pytest.mark.parametrize(
    ("title", "kind"),
    [
        ("Resumo", "abstract"), ("Introdução", "introduction"), ("Referencial Teórico", "related_work"),
        ("Fundamentação teórica", "related_work"), ("Materiais e Métodos", "methodology"),
        ("Metodologia", "methodology"), ("Resultados e discussão", "results"), ("Considerações finais", "conclusion"),
        ("CONCLUSÕES", "conclusion"), ("Referências bibliográficas", "references"), ("Outra coisa", "body"),
    ],
)  # fmt: skip
def test_section_kinds(title, kind):
    assert classify_section_kind(title) == kind


def test_abntex2_document(tmp_path: Path):
    (tmp_path / "refs.bib").write_text("@book{silva, title={A}}\n@book{lima, title={B}}\n", encoding="utf-8")
    tex = tmp_path / "tcc.tex"
    tex.write_text(
        r"""\documentclass{abntex2}
\titulo{Um divisor de águas}
\begin{document}
\imprimircapa
\begin{resumo}
O trabalho mede o cache.
\end{resumo}
\begin{resumo}[Abstract]
\begin{otherlanguage*}{english}
The work measures the cache of a server in the lab.
\end{otherlanguage*}
\end{resumo}
\begin{siglas}
\item[RNRP] Rede neural recorrente profunda
\end{siglas}
\textual
\chapter{Introdução}
A RNRP lê. A RNRP escreve. A RNRP para. Isso segue \citeonline{silva} e \apud{lima}{ausente}.
\begin{citacao}
A gente fez um divisor de águas pra ajudar.
\end{citacao}
\begin{quadro}
\caption{Os dados do teste.}\label{qua:dados}
\fonte{o autor}
\end{quadro}
\bibliography{refs}
\end{document}
""",
        encoding="utf-8",
    )
    report = lint_file(tex)
    assert [s.text for s in report.document.sections[0].sentences] == ["O trabalho mede o cache."]
    assert report.document.sections[0].kind == "abstract"
    found = {(i.rule_id, i.match) for i in report.issues if i.rule_id not in ("SC001",)}
    assert found == {("LX007", "ausente"), ("LX006", "qua:dados")}


def test_latex_accents_match_the_vocabulary():
    report = lint_text(r"Isso \'e um divisor de \'aguas.", doc_format="latex")
    assert [i.rule_id for i in report.issues] == ["AI001"]
