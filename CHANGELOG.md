# Changelog

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

## [0.2.0] - 2026-12-10
### Adicionado
- `src/archon/config.py`: configuração de verdade — `config/archon.yaml` + variáveis de ambiente (`ARCHON_MAX_RETRIES`, `ARCHON_LOG_LEVEL`, `ARCHON_LLM_PROVIDER`), com aviso e fallback para valores inválidos.
- `src/archon/__main__.py`: `python -m archon "objetivo"` passa a funcionar.
- Opções `--config` e `--version` na CLI; `--max-retries` agora respeita a configuração quando omitido.
- `examples/failure_isolation.py`: exemplo de subagente que explode sem derrubar a orquestração.
- Lint com Ruff (`ruff check` + `ruff format --check`) no CI, além de testes e smoke test.
- 22 testes novos (total: 26), cobrindo configuração, LLM, isolamento de falhas, fallback, logging, CLI e ordem topológica.

### Corrigido
- **LLM morto**: `build_llm_client()` nunca era chamado; a camada de LLM não tinha efeito nenhum. Agora o `Archon` instancia o cliente e, com provedor real, o LLM redige a Recomendação Final (com fallback para o texto padrão se a API falhar).
- **Configuração morta**: `config/archon.yaml` existia mas nenhum código o lia; `ARCHON_MAX_RETRIES` e `ARCHON_LOG_LEVEL` também eram ignorados.
- **Log engolido**: sem `logging.basicConfig`, as aprovações (INFO) nunca apareciam no terminal; só as rejeições (WARNING) chegavam.
- **Subagente que explode matava a execução**: uma exceção em `execute()` derrubava o `run()` inteiro com traceback. Agora a falha é isolada, a subtarefa vira FAILED e as demais continuam.
- **Síntese incluía falhas**: resultados de subtarefas com falha apareciam nos destaques; agora só entregas aprovadas entram.
- **Fallback silencioso**: delegar para um agente sem a capacidade pedida não avisava nada; agora registra WARNING no log.
- **Ícone errado**: tarefas com falha mostravam ⚠️ no Markdown; agora mostram ❌.
- **Objetivo vazio na CLI**: `archon ""` morria com traceback; agora devolve erro limpo e exit 2.
- **README com URLs de placeholder**: selo de CI e URL de clone apontavam para `SEU-USUARIO/archon-agent`; corrigidos para `allyxzs/archon-agent`. Seção "Como Publicar no GitHub" removida (o repositório já está publicado).

## [0.1.0] - 2026-11-20
### Adicionado
- Arquitetura modular do agente **Archon** (`Planner`, `Delegator`, `Supervisor`, `Synthesizer`, `Orchestrator`).
- Prompts oficiais de sistema, delegação e síntese em `prompts/`.
- Subagentes padrão prontos para uso (`ResearchSubAgent`, `AnalystSubAgent`, `WriterSubAgent`, `ReviewerSubAgent`).
- Camada de LLM plugável (`MockLLMClient` e `OpenAICompatibleClient`).
- CLI executável (`python -m archon.cli`), exemplo rápido, testes automatizados e pipeline GitHub Actions.
