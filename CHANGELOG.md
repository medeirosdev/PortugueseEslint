# Changelog

## Não publicado

- `--fix` troca o gerundismo pelo infinitivo (*vamos estar enviando* → *vamos enviar*).
- `--fix` aplica a remoção de enchimento mesmo quando a palavra seguinte também é corrigida (*Vale ressaltar que realizamos a análise dos dados* → *Analisamos os dados*).
- A saída não quebra mais em consoles que não mostram todos os caracteres, como o Windows com a saída redirecionada.
- Os testes passam no Windows.

## 0.1.0

Primeira versão, criada a partir do EnglishEslint 0.3.0.

- 34 regras com vocabulário, mensagens e exemplos em português do Brasil.
- Sílabas, índice de Flesch, abreviações e voz passiva próprios do português.
- Suporte a abnTeX2 e a citações autor-data da ABNT. Trechos em inglês ou espanhol, citações longas e referências não são avaliados.
- Perfil `thesis` e modelo `tcc-abnt` para TCCs, dissertações e teses.
- Limites do perfil padrão medidos em artigos da SciELO.
- Detecção de padrões de IA experimental, ainda sem medição em textos de IA.
