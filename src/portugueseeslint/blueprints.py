"""Human-readable academic writing blueprints and LaTeX skeletons."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Blueprint:
    key: str
    title: str
    audience: str
    guide_markdown: str
    latex_skeleton: str


BLUEPRINTS: dict[str, Blueprint] = {
    "imrad": Blueprint(
        key="imrad",
        title="Artigo de pesquisa (IMRaD)",
        audience="Artigos de revista, trabalhos de disciplina e de pós-graduação",
        guide_markdown="""# Modelo: artigo de pesquisa (IMRaD)

## Regras de escrita
1. **Comece pelo problema.** Nunca abra com "No cenário atual, cada vez mais...".
2. **Uma ideia por parágrafo.** Abra com a afirmação e depois explique ou comprove.
3. **Use o verbo.** "Avaliamos X", e não "foi realizada a avaliação de X".
4. **Varie o tamanho das frases.** Alterne frases curtas (8 a 12 palavras) e médias (18 a 24).
5. **Argumento em parágrafos**, e não em listas com rótulos em negrito.

## Seções
- **Resumo (100 a 250 palavras, sem citações):** problema, lacuna, método e resultado medido. Inclua 3 a 5 palavras-chave.
- **1. Introdução (3 a 5 parágrafos):**
  - Problema específico e por que importa, com números ou fontes.
  - Lacuna dos trabalhos anteriores, citados pelo nome.
  - Sua proposta e a ideia central.
  - Contribuições e resultados concretos.
- **2. Trabalhos relacionados:** agrupe por abordagem, e não "A fez X. B fez Y."
- **3. Metodologia:** explique passo a passo e diga *por que* cada escolha foi feita.
- **4. Resultados:** dados e ambiente primeiro, depois as respostas às perguntas de pesquisa.
- **5. Discussão e limitações:** diga onde o método falha.
- **6. Conclusão (1 ou 2 parágrafos):** resposta principal e 1 ou 2 perguntas em aberto, sem repetir o resumo.
""",
        latex_skeleton=r"""\documentclass[11pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[brazilian]{babel}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{hyperref}

\title{Título específico, com o método e o problema}
\author{Nome do Autor \\ Departamento, Universidade}
\date{\today}

\begin{document}
\maketitle

\begin{abstract}
% 100 a 250 palavras, sem citações nem abertura genérica.
% 1) Problema concreto. 2) Lacuna. 3) Método. 4) Resultado medido.
\end{abstract}

\section{Introdução}
% Parágrafo 1: o problema exato e seu custo, com fonte.
% Parágrafo 2: a lacuna deixada pelos trabalhos anteriores.
% Parágrafo 3: sua proposta e os principais resultados.

\section{Trabalhos relacionados}
% Organize por tema ou abordagem, e não autor por autor.

\section{Metodologia}
% Descreva dados, etapas e componentes reais (\texttt{...}).
% Justifique cada escolha.

\section{Resultados}
% Dados, equipamento, referências de comparação e métricas primeiro.
% Números exatos, sem adjetivos de elogio.

\section{Discussão e limitações}
% Casos de erro, concessões e restrições do estudo.

\section{Conclusão}
% Resposta principal (sem repetir o resumo) e 1 ou 2 próximos passos.

\bibliographystyle{plain}
\bibliography{referencias}
\end{document}
""",
    ),
    "tcc-abnt": Blueprint(
        key="tcc-abnt",
        title="TCC, dissertação ou tese em ABNT (abnTeX2)",
        audience="Graduação, mestrado e doutorado em universidades brasileiras",
        guide_markdown="""# Modelo: TCC, dissertação ou tese (abnTeX2)

Use com o perfil `thesis`. Confira também o manual da sua universidade, que pode mudar margens e capa.

## Regras
- **Resumo:** 150 a 500 palavras em um só parágrafo, sem citações (ABNT NBR 6028), com palavras-chave. O *Abstract* traduz o mesmo texto. O PortugueseEslint não avalia trechos em inglês.
- **Introdução:** contexto curto, problema, objetivo geral, objetivos específicos, justificativa e estrutura do trabalho.
- **Referencial teórico:** organize por tema e termine com a lacuna que o trabalho trata.
- **Citações:** `\\cite{chave}` para (SILVA, 2020) e `\\citeonline{chave}` para Silva (2020). Citação direta com mais de 3 linhas vai no ambiente `citacao`.
- **Figuras, tabelas e quadros:** sempre com fonte e mencionados no texto.
- **Siglas:** nome por extenso na primeira vez, seguido da sigla entre parênteses.
- **Considerações finais:** responda ao objetivo, diga os limites e sugira 1 ou 2 trabalhos futuros específicos.
""",
        latex_skeleton=r"""\documentclass[12pt,a4paper,oneside,english,brazil]{abntex2}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage[alf]{abntex2cite}

\titulo{Título do trabalho}
\autor{Nome do Autor}
\local{Cidade}
\data{Ano}
\orientador{Nome do Orientador}
\instituicao{Universidade \par Curso}
\tipotrabalho{Monografia}
\preambulo{Trabalho de Conclusão de Curso apresentado como requisito parcial para o título de Bacharel.}

\begin{document}
\imprimircapa
\imprimirfolhaderosto

\begin{resumo}
% 150 a 500 palavras em um parágrafo, sem citações.
% Contexto, objetivo, método, resultado e conclusão.

\textbf{Palavras-chave}: primeira. segunda. terceira.
\end{resumo}

\begin{resumo}[Abstract]
\begin{otherlanguage*}{english}
% English version of the same text.
\end{otherlanguage*}
\end{resumo}

\pdfbookmark[0]{\contentsname}{toc}
\tableofcontents*
\textual

\chapter{Introdução}
% Problema concreto, objetivo geral, objetivos específicos e justificativa.

\chapter{Referencial teórico}
% Organize por tema. Termine com a lacuna.

\chapter{Metodologia}
% O que foi feito, com quais dados e por quê.

\chapter{Resultados e discussão}
% Mostre a tabela ou figura, cite-a com \ref{} e explique o que ela mostra.

\chapter{Considerações finais}
% Responda ao objetivo, diga os limites e o próximo passo.

\postextual
\bibliography{referencias}
\end{document}
""",
    ),
    "ieee": Blueprint(
        key="ieee",
        title="Artigo de conferência IEEE",
        audience="Computação, engenharia elétrica, sistemas e IA",
        guide_markdown="""# Modelo: artigo de conferência IEEE

- Frases de 14 a 24 palavras, porque as colunas são estreitas.
- **Resumo:** até 200 palavras, sem citações, terminando no melhor resultado medido.
- **Introdução:** termine com 2 ou 3 contribuições verificáveis.
- **Projeto do sistema:** ligue o texto aos componentes e às funções do código (`--code ./src`).
- **Avaliação:** organize em 2 a 4 perguntas de pesquisa. Cada afirmação aponta para uma figura, tabela ou métrica.
- **Conclusão:** até 150 palavras, com o resultado, uma limitação e um próximo passo.
""",
        latex_skeleton=r"""\documentclass[conference]{IEEEtran}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[brazilian]{babel}
\usepackage{cite}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}

\title{Título técnico e curto do sistema ou método}
\author{\IEEEauthorblockN{Nome do Autor}
\IEEEauthorblockA{Departamento, Universidade}}

\begin{document}
\maketitle

\begin{abstract}
% Até 200 palavras, sem citações: problema, lacuna, método, resultado.
\end{abstract}

\section{Introdução}
% Comece pelo gargalo concreto e termine com as contribuições.

\section{Trabalhos relacionados}
% Compare com as referências mais próximas.

\section{Projeto do sistema}
% Arquitetura e implementação, com nomes reais (\texttt{...}).

\section{Avaliação}
% Ambiente, comparações e respostas às perguntas de pesquisa.

\section{Ameaças à validade}
% Limites dos dados, do equipamento e dos casos testados.

\section{Conclusão}
% Síntese curta e próximo passo concreto.

\bibliographystyle{IEEEtran}
\bibliography{referencias}
\end{document}
""",
    ),
    "lab-report": Blueprint(
        key="lab-report",
        title="Relatório de laboratório ou experimento",
        audience="Relatórios de graduação e trabalhos de programação e engenharia",
        guide_markdown="""# Modelo: relatório de laboratório

Use com o perfil `report-tech` ou `academic-simple`.

- **Seja direto.** O professor avalia clareza, reprodução e análise honesta dos erros.
- **Objetivo (1 parágrafo curto):** o que você construiu ou testou e qual hipótese verificou.
- **Materiais e implementação:** ambiente, parâmetros e funções principais do código.
- **Procedimento:** o que você executou, em ordem.
- **Resultados:** tabela ou gráfico primeiro, depois a tendência em 1 ou 2 parágrafos, com unidades.
- **Análise de erros:** explique a diferença entre o esperado e o medido.
- **Conclusão:** 3 ou 4 frases que dizem se o objetivo foi atingido.
""",
        latex_skeleton=r"""\documentclass[11pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[brazilian]{babel}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{hyperref}

\title{Relatório: título do experimento}
\author{Nome (matrícula) \\ Disciplina --- Universidade}
\date{\today}

\begin{document}
\maketitle

\section{Objetivo}
% O que o experimento testa, em 2 a 4 frases.

\section{Materiais e implementação}
% Equipamento, versões, parâmetros e módulos principais (\texttt{...}).

\section{Procedimento}
% Como as medidas foram feitas.

\section{Resultados}
% Valores com unidades, comparados ao esperado.

\section{Análise de erros}
% Fontes de ruído, desvios e gargalos.

\section{Conclusão}
% O objetivo foi atingido? Responda em 3 ou 4 frases.

\end{document}
""",
    ),
    "literature-review": Blueprint(
        key="literature-review",
        title="Revisão de literatura",
        audience="Pós-graduação, capítulo de referencial teórico e artigos de revisão",
        guide_markdown="""# Modelo: revisão de literatura

- **Organize por tema, nunca autor por autor.** Agrupe por mecanismo, premissa ou concessão.
- **Toda afirmação tem `\\cite{...}`.** Nunca escreva "muitos autores mostram" sem dizer quais.
- **Compare:** diga *onde* A supera B e *em que condição* deixa de valer.
- **Termine com a lacuna:** ligue a revisão a uma pergunta sem resposta.
""",
        latex_skeleton=r"""\documentclass[11pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[brazilian]{babel}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{hyperref}

\title{Revisão estruturada sobre o tema X}
\author{Nome do Autor \\ Universidade}
\date{\today}

\begin{document}
\maketitle

\begin{abstract}
% Escopo, critérios de seleção, classificação proposta e principal lacuna.
\end{abstract}

\section{Introdução e escopo}
% Pergunta de pesquisa, bases consultadas e critérios de inclusão.

\section{Classificação das abordagens}
% 2 a 4 categorias claras.

\section{Análise comparativa}
% Pontos fortes, premissas e falhas de cada categoria, com \cite{...}.

\section{Problemas em aberto}
% 2 ou 3 lacunas específicas e testáveis.

\section{Conclusão}
% O que está resolvido e o que falta.

\bibliographystyle{plain}
\bibliography{referencias}
\end{document}
""",
    ),
    "thesis-chapter": Blueprint(
        key="thesis-chapter",
        title="Capítulo de TCC, dissertação ou tese",
        audience="Quem já tem o documento principal e vai escrever um capítulo",
        guide_markdown="""# Modelo: capítulo

- Abra com um parágrafo que diz qual pergunta o capítulo responde.
- Mantenha parágrafos de 70 a 130 palavras.
- Não comece parágrafos seguidos com "Além disso" ou "Nesse sentido". Use a ideia principal.
- Feche com um resumo curto que leva ao próximo capítulo.
""",
        latex_skeleton=r"""\chapter{Título do capítulo}
\label{cap:exemplo}

% 1 parágrafo: o que o capítulo cobre e como ajuda o objetivo do trabalho.

\section{Contexto do problema}
% Ligação concreta com o capítulo anterior.

\section{Método proposto}
% Passo a passo, com equações e módulos reais do código (\texttt{...}).

\section{Validação}
% Ambiente, métricas, comparações e análise de erros.

\section{Resumo do capítulo}
% 1 parágrafo curto, ligando ao próximo.
""",
    ),
}


def get_blueprint(name: str) -> Blueprint:
    if name not in BLUEPRINTS:
        valid = ", ".join(sorted(BLUEPRINTS))
        raise ValueError(f"Modelo desconhecido: '{name}'. Disponíveis: {valid}")
    return BLUEPRINTS[name]
