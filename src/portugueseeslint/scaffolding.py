"""Scaffolding (`portugueseeslint init`) for Claude CLI, Antigravity CLI, and project config."""

from __future__ import annotations

import json
from pathlib import Path

from portugueseeslint.config import PROFILES

DEFAULT_CONFIG_YAML = """# Configuração do PortugueseEslint
# Perfis: academic-clear | thesis | academic-strict | academic-simple | report-tech
profile: {profile}

# Toda configuração do perfil pode ser trocada (veja `portugueseeslint profiles`)
# min_ai_score: {min_ai_score}
# min_clarity_score: {min_clarity_score}
# fail_on_errors: true

# Severidade de cada regra: off | info | warning | error
rules:
  AI001: error

# Expressões proibidas neste projeto, apontadas como CB001 (opcional)
custom_banlist:
  # "caixa-preta mágica": "modelo sem explicação"

# Termos da área que as regras devem ignorar (opcional)
ignore_terms:
  # - mitigar
"""

AGENT_RULES_CONTENT = """<!-- PORTUGUESEESLINT:START -->
## Qualidade do português acadêmico (PortugueseEslint)

Todo texto acadêmico em português deste repositório (`.tex`, `.md`, relatórios, artigos) deve ser claro e natural, sem cara de texto gerado por IA.

### As 10 regras da escrita clara
1. **Comece pelo problema.** Nunca abra com *"No cenário atual..."*, *"Em um mundo cada vez mais..."* ou *"Nos dias de hoje..."*.
2. **Evite clichês de IA.** Não use *mergulhar em, tapeçaria, divisor de águas, miríade, na vanguarda, desbloquear o potencial*. Não acumule *papel crucial, abordagem inovadora, insights valiosos, impacto significativo, lançar luz sobre*.
3. **Use o verbo.** Escreva *analisamos os dados*, e não *foi realizada a análise dos dados*.
4. **Prefira a palavra simples.** *Explicar* em vez de *elucidar*, *permitir* em vez de *ensejar*, *esse* em vez de *supracitado*.
5. **Sem contrastes e trios prontos.** Evite *"Não é apenas X, é Y"* e elogios em trio (*"robusto, escalável e eficiente"*).
6. **Escreva parágrafos ligados.** Evite listas `\\item \\textbf{Rótulo:} ...` no lugar do argumento.
7. **Controle o tamanho das frases.** Divida as que passam do limite do perfil e alterne frases curtas (8 a 12 palavras) com médias (18 a 24).
8. **Dê a fonte.** Nunca escreva *"Estudos recentes mostram..."* sem `\\cite{...}`. Ao explicar uma implementação, use nomes reais do código.
9. **Corte o enchimento.** Apague *"vale ressaltar que"*, *"é importante destacar que"* e exageros (*drasticamente, sem precedentes*).
10. **A conclusão não repete o resumo.** Trate de implicações, limites e próximos passos.

### Verificação obrigatória
Depois de criar ou editar QUALQUER artigo ou relatório `.tex` ou `.md` em português, rode:
```bash
portugueseeslint check <arquivo> --format agent
```
(Use `--code <pasta>` quando o texto descrever código deste repositório.)

A tarefa só termina quando a saída mostrar:
- `RESULT: PASS`
- `errors=0`
- `AI_PATTERNS` e `CLARITY` no mínimo indicado

Corrija cada linha apontada. Não afrouxe a configuração nem inclua comentários `portugueseeslint-disable`. Nunca invente dados, fontes ou números para satisfazer uma regra.
<!-- PORTUGUESEESLINT:END -->
"""

SKILL_MD_CONTENT = """---
name: portugueseeslint
description: Garante português acadêmico claro em artigos LaTeX, TCCs, relatórios e textos técnicos com a verificação do PortugueseEslint.
---

# Escrita acadêmica em português com o PortugueseEslint

Use esta skill ao escrever, editar ou revisar textos acadêmicos em português: artigos (`.tex`), TCCs, dissertações, teses e relatórios.

## Passos

1. **Planeje a estrutura antes do texto:**
   - Em um documento novo, veja um modelo com `portugueseeslint blueprint imrad` (ou `tcc-abnt`, `ieee`, `lab-report`, `literature-review`, `thesis-chapter`).
   - Reúna fatos, números, citações e nomes reais do código antes de escrever.

2. **Escreva com clareza:**
   - Comece pelo problema concreto.
   - Uma ideia por parágrafo, com frases curtas e de tamanho variado.
   - Verbos diretos (*analisamos*) em vez de *foi realizada a análise de*.
   - Parágrafos ligados em vez de listas `\\item \\textbf{Rótulo:} ...`.
   - Cite cada afirmação sobre a literatura com `\\cite{...}` e dê números em vez de elogios.
   - Se faltar um dado ou uma fonte, pergunte ao autor. Nunca invente.

3. **Rode a verificação:**
   ```bash
   portugueseeslint check <artigo.tex> --format agent
   ```
   Se houver código no repositório, inclua `--code`:
   ```bash
   portugueseeslint check <artigo.tex> --code ./src --format agent
   ```

4. **Repita até passar:**
   - Corrija primeiro cada `[ERROR]`, depois os `[WARNING]`.
   - Rode de novo até `RESULT: PASS` (`errors=0` e as duas notas no mínimo).
   - `portugueseeslint check <arquivo> --fix` aplica as trocas seguras.
   - Não desligue regras, não inclua comentários `portugueseeslint-disable` e não crie baseline, a menos que o usuário peça.
"""

CLAUDE_HOOK_COMMAND = "portugueseeslint hook"


class ScaffoldError(Exception):
    """An existing project file could not be updated safely."""


def _upsert_marked_section(path: Path, section_text: str, force: bool = False) -> str:
    start_marker = "<!-- PORTUGUESEESLINT:START -->"
    end_marker = "<!-- PORTUGUESEESLINT:END -->"

    if path.exists():
        existing = path.read_text(encoding="utf-8")
        if start_marker in existing and end_marker in existing:
            if not force:
                return "mantido (já configurado)"
            before = existing.split(start_marker, 1)[0]
            after = existing.split(end_marker, 1)[1]
            updated = before.rstrip() + ("\n\n" if before.strip() else "") + section_text.strip() + "\n" + after.lstrip()
            path.write_text(updated, encoding="utf-8")
            return "atualizado"
        updated = existing.rstrip() + "\n\n" + section_text.strip() + "\n"
        path.write_text(updated, encoding="utf-8")
        return "seção incluída"

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Instruções de escrita do projeto\n\n" + section_text.strip() + "\n", encoding="utf-8")
    return "criado"


def _write_if_needed(path: Path, content: str, force: bool = False) -> str:
    if path.exists() and not force:
        return "mantido (já existe)"
    status = "sobrescrito" if path.exists() else "criado"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return status


def _load_claude_settings(path: Path) -> dict:
    """Read .claude/settings.json, refusing to continue if its contents would be lost."""
    if not path.exists():
        return {}
    problem = ""
    data = None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig").strip() or "{}")
    except ValueError as exc:
        problem = f"o JSON é inválido ({exc})"
    else:
        hooks = data.get("hooks", {}) if isinstance(data, dict) else None
        post_tool = hooks.get("PostToolUse", []) if isinstance(hooks, dict) else None
        if not isinstance(post_tool, list) or not all(isinstance(e, dict) for e in post_tool):
            problem = "a estrutura não é a que o Claude Code espera"
    if problem:
        raise ScaffoldError(f"Não foi possível incluir o hook em {path}: {problem}. Corrija o arquivo e rode init de novo.")
    return data


def _configure_claude_hook(settings_path: Path, data: dict) -> str:
    post_tool = data.setdefault("hooks", {}).setdefault("PostToolUse", [])
    status = "configurado"
    for entry in post_tool:
        for hook in entry.get("hooks", []):
            command = str(hook.get("command", ""))
            if "portugueseeslint" not in command:
                continue
            # Version 0.1 installed an inline script whose output never reached the agent.
            if "subprocess.call(['portugueseeslint'" not in command:
                return "mantido (hook já configurado)"
            hook["command"] = CLAUDE_HOOK_COMMAND
            status = "atualizado"
    if status == "configurado":
        post_tool.append(
            {"matcher": "Edit|Write", "hooks": [{"type": "command", "command": CLAUDE_HOOK_COMMAND}]}
        )
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return status


def scaffold_project(
    project_dir: Path,
    profile: str = "academic-clear",
    with_claude_hook: bool = False,
    force: bool = False,
) -> list[tuple[str, str]]:
    """Initialize PortugueseEslint config + Claude CLI & Antigravity CLI instructions/skills."""
    results: list[tuple[str, str]] = []
    settings_path = project_dir / ".claude" / "settings.json"
    # Checked first so that a failure leaves the project untouched
    settings = _load_claude_settings(settings_path) if with_claude_hook else {}
    project_dir.mkdir(parents=True, exist_ok=True)

    cfg_path = project_dir / ".portugueseeslint.yml"
    status = _write_if_needed(cfg_path, DEFAULT_CONFIG_YAML.format(profile=profile, **{k: PROFILES[profile][k] for k in ("min_ai_score", "min_clarity_score")}), force=force)
    results.append((str(cfg_path), status))

    claude_md = project_dir / "CLAUDE.md"
    results.append((str(claude_md), _upsert_marked_section(claude_md, AGENT_RULES_CONTENT, force=force)))

    agents_md = project_dir / "AGENTS.md"
    results.append((str(agents_md), _upsert_marked_section(agents_md, AGENT_RULES_CONTENT, force=force)))

    claude_skill = project_dir / ".claude" / "skills" / "portugueseeslint" / "SKILL.md"
    results.append((str(claude_skill), _write_if_needed(claude_skill, SKILL_MD_CONTENT, force=force)))

    agy_skill = project_dir / ".agents" / "skills" / "portugueseeslint" / "SKILL.md"
    results.append((str(agy_skill), _write_if_needed(agy_skill, SKILL_MD_CONTENT, force=force)))

    if with_claude_hook:
        results.append((str(settings_path), _configure_claude_hook(settings_path, settings)))

    return results
