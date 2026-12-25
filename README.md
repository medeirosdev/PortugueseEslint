<p align="center">
  <img src="assets/logo.svg" alt="Logo do PortugueseEslint" width="132" height="132" />
</p>

<h1 align="center">PortugueseEslint</h1>

<p align="center">
  <strong>Um ESLint para português acadêmico claro, em LaTeX, Markdown, TCCs, artigos e agentes de linha de comando.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/depend%C3%AAncias-zero-10B981?style=flat-square" alt="Zero dependências" />
  <img src="https://img.shields.io/badge/regras-34-6366F1?style=flat-square" alt="34 regras" />
  <img src="https://img.shields.io/badge/formatos-LaTeX%20%7C%20Markdown-0EA5E9?style=flat-square" alt="Formatos" />
  <img src="https://img.shields.io/badge/licen%C3%A7a-MIT-F59E0B?style=flat-square" alt="Licença MIT" />
</p>

---

O PortugueseEslint lê seu artigo ou TCC e aponta, com arquivo e linha, o que dificulta a leitura e o que soa como texto pronto de IA. Ele não usa IA nem internet: o mesmo texto sempre recebe o mesmo resultado.

Ele é a versão em português do [EnglishEslint](https://github.com/medeirosdev/EnglishEslint), com vocabulário, gramática e limites próprios. Os dois podem ser instalados juntos.

| Exemplo | Resultado | Padrões de IA / Clareza |
| --- | :---: | :---: |
| [`artigo_com_cara_de_ia.tex`](examples/artigo_com_cara_de_ia.tex) | **Reprovado** | **0 / 48** |
| [`artigo_claro.tex`](examples/artigo_claro.tex) | **Aprovado** | **98 / 100** |

## O que ele faz

- **Duas notas:** *padrões de IA* e *clareza* são avaliadas em separado.
- **Limites de textos reais:** o tamanho das frases e dos parágrafos foi [medido em artigos da SciELO](benchmarks/RESULTS.md) de 2017 e 2018.
- **Feito para o português:** sílabas e índice de Flesch adaptados, voz passiva com *ser* e com *-se*, gerundismo, excesso de *que* e verbos escondidos (*foi realizada a análise dos dados*).
- **ABNT e abnTeX2:** entende `\citeonline`, `\apud`, `resumo`, `citacao`, `quadro` e citações como (SILVA, 2010). O *Abstract* em inglês e as citações diretas longas não são avaliados.
- **Referências do LaTeX:** acha `\ref` sem destino, figura que o texto não menciona, `\cite` que falta no `.bib` e sigla sem explicação.
- **Correção automática (`--fix`):** troca só o que não muda o sentido nem a gramática.
- **Relatório em HTML:** um arquivo para mandar ao orientador, com cada problema marcado no texto.
- **Agentes:** `portugueseeslint init` prepara o projeto para o Claude CLI e o Antigravity CLI.

## Instalação

```bash
git clone https://github.com/medeirosdev/PortugueseEslint.git
cd PortugueseEslint
uv tool install --editable .
```

Ou, sem clonar:

```bash
pip install git+https://github.com/medeirosdev/PortugueseEslint.git
```

O comando é `portugueseeslint`, com o atalho `pteslint`.

## Uso

```bash
portugueseeslint check artigo.tex                        # verifica
portugueseeslint check tcc.tex --profile thesis          # TCC, dissertação ou tese
portugueseeslint check artigo.tex --sections             # métricas de cada seção
portugueseeslint check artigo.tex --code ./src           # confere nomes de funções citados
portugueseeslint check artigo.tex --format html -o relatorio.html
```

Os arquivos de `\input` e `\include` são lidos junto, e cada problema aparece no arquivo de origem.

### Corrigir o que é simples

```bash
portugueseeslint check artigo.tex --fix-dry-run   # mostra as mudanças
portugueseeslint check artigo.tex --fix           # aplica e verifica de novo
```

| Antes | Depois |
| --- | --- |
| Vale ressaltar que a latência subiu. | A latência subiu. |
| Falhou devido ao fato de que a fila encheu. | Falhou porque a fila encheu. |
| Realizamos a análise dos dados. | Analisamos os dados. |
| Vamos estar enviando os dados. | Vamos enviar os dados. |

Trechos entre aspas nunca são alterados.

### Começar em um texto que já existe

```bash
portugueseeslint check tcc/ --write-baseline .portugueseeslint-baseline.json   # registra o que já existe
portugueseeslint check tcc/ --baseline .portugueseeslint-baseline.json         # mostra só o que é novo
portugueseeslint check tcc/ --diff main                                        # só as linhas alteradas
```

### Com agentes

```bash
portugueseeslint init --profile academic-clear --claude-hook
portugueseeslint check artigo.tex --format agent
```

O `init` cria `.portugueseeslint.yml`, `CLAUDE.md`, `AGENTS.md` e as skills. Com `--claude-hook`, cada `.tex` editado pelo Claude é verificado na hora. Na saída `agent` e no JSON, os nomes dos campos ficam em inglês:

```text
RESULT: FAIL | FILE: examples/artigo_com_cara_de_ia.tex | AI_PATTERNS: 0/100 (min 90) | CLARITY: 48/100 (min 80) | PROFILE: academic-clear
METRICS: words=314 sentences=22 avg_len=14.3 rhythm_std=8.1 flesch=26.6 errors=19 warnings=28 info=2
ISSUES:
- examples/artigo_com_cara_de_ia.tex:12 [ERROR] [AI001] (Resumo) Clichê de IA: "mergulha na" | FIX: Sugestão: examinar ou analisar
- examples/artigo_com_cara_de_ia.tex:12 [WARNING] [AI004] (Resumo) Verbo escondido em substantivo: "Foi realizada a avaliação das" | FIX: Sugestão: avaliar, com sujeito claro
- examples/artigo_com_cara_de_ia.tex:16 [WARNING] [LX003] (Introdução) Afirmação sobre a literatura sem citação: "Estudos recentes mostram" | FIX: Cite a fonte com \cite{...} e diga o resultado específico.
...
NEXT_ACTION: Corrija todos os ERROR e depois reduza os WARNING até AI_PATTERNS >= 90, CLARITY >= 80, e errors=0. Rode `portugueseeslint check` de novo para conferir.
```

### Começar do zero

```bash
portugueseeslint blueprint                            # lista os modelos
portugueseeslint blueprint tcc-abnt --latex -o tcc.tex
```

Modelos: `imrad`, `tcc-abnt`, `ieee`, `lab-report`, `literature-review` e `thesis-chapter`.

## As 34 regras

As regras do primeiro grupo formam a nota de padrões de IA. As demais formam a nota de clareza.

| Grupo | Regras | O que apontam |
| --- | --- | --- |
| **Padrões de IA** | `AI001`, `AI002`, `AI007`, `ST001`, `ST002`, `ST006`, `LX001`, `RD002` | Clichês (*mergulhar em, divisor de águas*), aberturas genéricas, expressões prontas acumuladas, "não é apenas X, é Y", trios de adjetivos, conclusões prontas, listas com rótulo em negrito, frases todas do mesmo tamanho |
| **Palavras** | `AI003`–`AI006`, `AC001`, `AC002` | Enchimento (*vale ressaltar que*), verbos escondidos, palavras rebuscadas (*destarte, ensejar*), exagero, fala informal, siglas sem explicação |
| **Frases** | `ST003`–`ST005` | Excesso de travessões, conectivos empilhados, sequências na voz passiva |
| **Leitura** | `RD001`, `RD003`–`RD008` | Frases e parágrafos longos, Flesch baixo, vírgulas e *que* demais, ponto e vírgula, parênteses, números acumulados |
| **LaTeX e referências** | `LX002`–`LX007` | Listas em excesso, "estudos mostram" sem fonte, Markdown no LaTeX, `\ref`, figuras e `\cite` com problema |
| **Resumo** | `SC001`, `SC002` | Tamanho e citações no resumo, conclusão que repete o resumo |
| **Projeto** | `CB001`, `CG001` | Suas expressões proibidas e nomes de código que não existem |

Para ver a explicação e um exemplo: `portugueseeslint rules --id AI004`.

## Perfis e configuração

| Perfil | Para | Frase | Parágrafo | Flesch mínimo | Resumo | Mínimos IA / clareza |
| --- | --- | ---: | ---: | ---: | ---: | :---: |
| `academic-clear` *(padrão)* | Artigos | 45 palavras | 180 | 8 | 80–300 | 90 / 80 |
| `thesis` | TCC, dissertação e tese | 45 palavras | 180 | 8 | 150–500 | 90 / 80 |
| `academic-strict` | Texto que um agente reescreve até ficar fácil | 32 palavras | 150 | 18 | 100–250 | 90 / 85 |
| `academic-simple` | Trabalhos de disciplina | 25 palavras | 120 | 28 | 80–250 | 90 / 85 |
| `report-tech` | Relatórios técnicos | 30 palavras | 140 | 18 | 50–250 | 90 / 82 |

O perfil padrão aponta o que foge do comum em artigos publicados. Uma frase de 45 palavras ainda é longa: para um texto fácil de ler, use `academic-strict`.

Arquivo `.portugueseeslint.yml`:

```yaml
profile: thesis
min_ai_score: 90
min_clarity_score: 80
max_sentence_words: 35

rules:
  AI005: off
  ST005: info

custom_banlist:
  "caixa-preta mágica": "modelo sem explicação"

ignore_terms:      # aceita o verbo no infinitivo ou a forma exata
  - mitigar
```

Para uma linha só, use um comentário. O texto depois de `--` é o motivo:

```latex
% portugueseeslint-disable-next-line AI001 -- título de um livro
O livro \emph{Divisor de Águas} trata do tema.
```

Em Markdown: `<!-- portugueseeslint-disable-next-line AI001 -->`.

## Dá para confiar?

**Artigos humanos passam.** De 40 artigos da SciELO que não usamos para ajustar as regras, 36 passam no perfil padrão. Os outros 4 têm clichês isolados.

**A detecção de IA é experimental.** Medimos que as regras quase não acusam textos humanos, mas **ainda não medimos quantos textos de IA elas encontram** em português. A lista de expressões foi escrita à mão e conferida apenas contra artigos humanos.

Use a nota de padrões de IA como uma lista de trechos a reescrever. Ela **não prova quem escreveu um texto**. Não use o PortugueseEslint para acusar ninguém.

O índice de Flesch usa as constantes de Martins et al. (1996) para o português do Brasil, em que um valor maior indica texto mais fácil. Método, tabelas e limitações estão em [benchmarks/RESULTS.md](benchmarks/RESULTS.md).

## GitHub Actions e pre-commit

```yaml
- uses: actions/checkout@v7
- uses: actions/setup-python@v7
  with:
    python-version: "3.12"
- run: pip install git+https://github.com/medeirosdev/PortugueseEslint.git
- run: portugueseeslint check artigo/main.tex --format github
```

```yaml
repos:
  - repo: https://github.com/medeirosdev/PortugueseEslint
    rev: v0.1.0        # use uma tag publicada ou o hash de um commit
    hooks:
      - id: portugueseeslint      # ou portugueseeslint-fix
        files: ^artigo/
```

Códigos de saída: `0` aprovado, `1` reprovado, `2` erro de uso ou de configuração.

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest
ruff check .
```

As mudanças de cada versão estão no [CHANGELOG](CHANGELOG.md). Licença [MIT](LICENSE).
