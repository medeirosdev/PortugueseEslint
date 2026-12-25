# Resultados das medições

Medições da versão 0.1.0 com o perfil padrão, `academic-clear`. Elas respondem a duas perguntas: artigos escritos por pessoas passam, e de onde vêm os limites?

## Resumo

- **Artigos humanos:** 36 de 40 artigos inéditos passam. Os 4 reprovados têm clichês isolados da regra `AI001`.
- **Clareza:** os 40 atingem a nota mínima.
- **Textos de IA:** ainda não medidos. A detecção é experimental.

## Método

- **Amostra:** 80 artigos em português da SciELO, publicados em 2017 e 2018, antes das ferramentas de escrita com IA. São 58 revistas, com no máximo 2 artigos de cada. Os endereços estão em [`human_corpus.json`](human_corpus.json).
- **Texto avaliado:** resumo e corpo. Tabelas, fórmulas, notas e citações diretas longas ficam de fora.
- **Divisão:** os artigos se alternam entre *ajuste* e *teste*. Regras e limites foram ajustados só com a primeira metade. A metade de teste foi medida uma vez, no fim.

## Artigos de teste

Artigos: 40 de 40, 235,333 palavras

- Notas medianas: padrões de IA 100, clareza 88
- Passam em padrões de IA: 36 de 40
- Atingem o mínimo de clareza: 40 de 40
- Passam em tudo com academic-clear: 36 de 40
- Passam em tudo com academic-strict: 0 de 40

| Regra | Nome | Nota | Artigos apontados | Problemas por 1.000 palavras |
| --- | --- | --- | ---: | ---: |
| `RD001` | long-sentence | clareza | 100% | 4.50 |
| `RD005` | clause-overload | clareza | 95% | 1.30 |
| `AI003` | weak-academic-hedge | clareza | 90% | 0.97 |
| `RD006` | semicolon-chaining | clareza | 88% | 0.81 |
| `RD007` | parenthetical-overload | clareza | 82% | 0.44 |
| `RD003` | paragraph-wall-of-text | clareza | 80% | 0.98 |
| `RD004` | readability-ceiling | clareza | 80% | 0.34 |
| `AI004` | zombie-nouns | clareza | 68% | 0.23 |
| `RD008` | stat-dumping-in-prose | clareza | 65% | 0.58 |
| `AI005` | inflated-vocabulary | clareza | 52% | 0.25 |
| `ST005` | passive-voice-cluster | clareza | 45% | 0.13 |
| `ST004` | mechanical-transitions | clareza | 38% | 0.13 |
| `AI006` | empty-intensifiers-hype | clareza | 28% | 0.06 |
| `ST003` | em-dash-overuse | clareza | 25% | 0.22 |
| `AC002` | undefined-acronym | clareza | 18% | 0.03 |
| `SC002` | abstract-conclusion-echo | clareza | 15% | 0.03 |
| `SC001` | abstract-discipline | clareza | 12% | 0.04 |
| `AC001` | academic-register | clareza | 10% | 0.06 |
| `LX003` | ungrounded-literature-claim | clareza | 10% | 0.03 |
| `AI001` | ai-cliche-vocabulary | IA | 10% | 0.02 |
| `LX002` | excessive-bullet-lists | clareza | 2% | 0.01 |
| `ST002` | empty-rule-of-three | IA | 2% | 0.00 |
| `AI002` | generic-ai-opening | IA | 0% | 0.00 |
| `AI007` | stacked-ai-phrasing | IA | 0% | 0.00 |
| `LX001` | ai-bold-lead-bullets | IA | 0% | 0.00 |
| `LX004` | latex-typography-hygiene | clareza | 0% | 0.00 |
| `LX005` | undefined-reference | clareza | 0% | 0.00 |
| `LX006` | uncited-float | clareza | 0% | 0.00 |
| `LX007` | missing-bib-entry | clareza | 0% | 0.00 |
| `RD002` | monotonous-sentence-rhythm | IA | 0% | 0.00 |
| `ST001` | formulaic-ai-contrast | IA | 0% | 0.00 |
| `ST006` | formulaic-ai-conclusion | IA | 0% | 0.00 |

## Artigos de ajuste

Artigos: 40 de 40, 199,815 palavras

- Notas medianas: padrões de IA 100, clareza 88
- Passam em padrões de IA: 40 de 40
- Atingem o mínimo de clareza: 36 de 40
- Passam em tudo com academic-clear: 36 de 40
- Passam em tudo com academic-strict: 1 de 40

| Regra | Nome | Nota | Artigos apontados | Problemas por 1.000 palavras |
| --- | --- | --- | ---: | ---: |
| `RD001` | long-sentence | clareza | 98% | 5.18 |
| `RD005` | clause-overload | clareza | 95% | 1.76 |
| `RD006` | semicolon-chaining | clareza | 92% | 0.87 |
| `AI003` | weak-academic-hedge | clareza | 80% | 0.67 |
| `RD003` | paragraph-wall-of-text | clareza | 75% | 0.87 |
| `RD007` | parenthetical-overload | clareza | 75% | 0.54 |
| `RD008` | stat-dumping-in-prose | clareza | 72% | 0.92 |
| `RD004` | readability-ceiling | clareza | 60% | 0.37 |
| `AI004` | zombie-nouns | clareza | 52% | 0.16 |
| `AI005` | inflated-vocabulary | clareza | 50% | 0.34 |
| `ST005` | passive-voice-cluster | clareza | 45% | 0.18 |
| `ST004` | mechanical-transitions | clareza | 28% | 0.11 |
| `AI006` | empty-intensifiers-hype | clareza | 22% | 0.10 |
| `SC002` | abstract-conclusion-echo | clareza | 18% | 0.04 |
| `AC002` | undefined-acronym | clareza | 15% | 0.04 |
| `ST003` | em-dash-overuse | clareza | 10% | 0.04 |
| `SC001` | abstract-discipline | clareza | 10% | 0.03 |
| `AC001` | academic-register | clareza | 8% | 0.15 |
| `LX002` | excessive-bullet-lists | clareza | 5% | 0.01 |
| `LX003` | ungrounded-literature-claim | clareza | 5% | 0.01 |
| `ST002` | empty-rule-of-three | IA | 2% | 0.01 |
| `AI001` | ai-cliche-vocabulary | IA | 0% | 0.00 |
| `AI002` | generic-ai-opening | IA | 0% | 0.00 |
| `AI007` | stacked-ai-phrasing | IA | 0% | 0.00 |
| `LX001` | ai-bold-lead-bullets | IA | 0% | 0.00 |
| `LX004` | latex-typography-hygiene | clareza | 0% | 0.00 |
| `LX005` | undefined-reference | clareza | 0% | 0.00 |
| `LX006` | uncited-float | clareza | 0% | 0.00 |
| `LX007` | missing-bib-entry | clareza | 0% | 0.00 |
| `RD002` | monotonous-sentence-rhythm | IA | 0% | 0.00 |
| `ST001` | formulaic-ai-contrast | IA | 0% | 0.00 |
| `ST006` | formulaic-ai-conclusion | IA | 0% | 0.00 |

## De onde vêm os limites

Percentis dos artigos de ajuste. Cada valor é a mediana entre os artigos, para que os longos não dominem:

| Medida | p10 | p50 | p90 | p95 | p98 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Palavras por frase | 14 | 27 | 49 | 58 | 66.5 |
| Vírgulas por frase | 0 | 2 | 5 | 6 | 8 |
| 'Que' por frase | 0 | 0 | 2 | 2 | 3 |
| Palavras por parágrafo | 41 | 91 | 154 | 182 | 230 |
| Frases por parágrafo | 1 | 3 | 6 | 7 | 8 |
| Flesch por seção | 5.76 | 20.9 | 33.2 | 33.2 | 33.2 |
| Desvio do tamanho das frases, por seção | 7.96 | 14.1 | 17.9 | 18.1 | 18.1 |

As frases são bem mais longas que em artigos em inglês, cuja mediana foi de 18 palavras na medição do EnglishEslint. O perfil padrão usa 45 palavras, um pouco abaixo do percentil 90. O `academic-strict` usa 32 e reprova quase todos os artigos publicados, de propósito.

## Limitações

- **A detecção de IA não foi medida em português.** A lista de expressões foi escrita à mão. A amostra só mostra que elas são raras em textos humanos.
- **Um clichê isolado reprova.** `AI001` é erro por padrão. Para que vire aviso, use `AI001: warning` na configuração.
- **Amostra pequena.** Com 40 artigos por metade, cada artigo vale 2,5 pontos percentuais.
- **Só artigos de revista.** TCCs e teses não foram medidos. O perfil `thesis` usa os mesmos limites, com o tamanho de resumo da ABNT.
- **As regras de LaTeX (`LX004` a `LX007`) não foram medidas**, porque os artigos vêm em XML. Elas têm testes automáticos.
- **O idioma é reconhecido por parágrafo.** Uma frase em inglês dentro de um parágrafo em português é avaliada.

## Reproduzir

```bash
python benchmarks/false_positives.py download              # baixa os artigos, em alguns minutos
python benchmarks/false_positives.py measure --split test
python benchmarks/false_positives.py percentiles --split tune
```

Os artigos pertencem aos autores e não são distribuídos aqui.
