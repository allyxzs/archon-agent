# Archon — Agente de Orquestração, Delegação, Planejamento e Supervisão

[![CI](https://github.com/allyxzs/archon-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/allyxzs/archon-agent/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Versão](https://img.shields.io/badge/versão-0.2.0-blue.svg)](CHANGELOG.md)

**Archon** é um agente orquestrador que coordena fluxos de trabalho complexos de ponta a ponta. Ele recebe um objetivo de alto nível, estrutura o plano de execução, delega subtarefas a agentes especialistas, supervisiona a qualidade das entregas e consolida os resultados em uma conclusão clara e acionável.

![Demonstração](assets/demo.gif)

## Principais Responsabilidades

1. **Planejamento (`Planner`)**: Decompõe objetivos em subtarefas ordenadas, mapeando dependências e capacidades necessárias.
2. **Delegação (`Delegator`)**: Seleciona o subagente mais adequado para cada subtarefa e distribui responsabilidades de forma estruturada. Se nenhum agente tiver a capacidade pedida, usa o primeiro como fallback **e avisa no log**.
3. **Supervisão (`Supervisor`)**: Valida entregas contra critérios de qualidade, gerencia retentativas em caso de falhas e garante aderência ao escopo.
4. **Síntese (`Synthesizer`)**: Reúne os resultados **aprovados** de todos os subagentes e apresenta uma conclusão consolidada.

## Arquitetura

```mermaid
flowchart TD
    U[Objetivo do Usuário] --> A[Archon Orchestrator]
    A --> P[1. Planner<br/>Decomposição & Dependências]
    P --> D[2. Delegator<br/>Distribuição de Tarefas]
    D --> S1[Subagente: Pesquisa]
    D --> S2[Subagente: Análise]
    D --> S3[Subagente: Redação]
    S1 --> V[3. Supervisor<br/>Validação & Retentativas]
    S2 --> V
    S3 --> V
    V --> SY[4. Synthesizer<br/>Consolidação Final]
    SY --> R[Conclusão & Relatório Final]
```

## Estrutura do Projeto

```text
archon-agent/
├── .github/workflows/ci.yml      # Pipeline de CI (ruff + testes + smoke)
├── config/archon.yaml            # Configurações de orquestração e supervisão (lidas de verdade)
├── prompts/
│   ├── system_prompt.md          # Prompt principal de identidade do Archon
│   ├── delegation_template.md    # Template de delegação para subagentes
│   └── synthesis_template.md     # Template de consolidação de resultados
├── src/archon/
│   ├── __init__.py
│   ├── __main__.py               # Permite `python -m archon "objetivo"`
│   ├── config.py                 # Carrega YAML + variáveis de ambiente
│   ├── models.py                 # Modelos de dados (Task, SubTask, Report, etc.)
│   ├── llm.py                    # Interface LLM plugável (Mock + OpenAI-compatível)
│   ├── planner.py                # Módulo de planejamento e decomposição
│   ├── delegator.py              # Módulo de roteamento e delegação
│   ├── supervisor.py             # Módulo de validação, revisão e retry
│   ├── synthesizer.py            # Módulo de síntese e conclusão
│   ├── subagents.py              # Interface BaseSubAgent e agentes de exemplo
│   ├── orchestrator.py           # Classe principal Archon
│   └── cli.py                    # Interface de linha de comando
├── examples/
│   ├── quickstart.py             # Exemplo completo pronto para executar
│   └── failure_isolation.py      # Subagente que explode sem derrubar a execução
├── tests/test_archon.py          # Suíte de testes automatizados (26 testes)
├── pyproject.toml
├── requirements.txt
├── .env.example
├── CHANGELOG.md
├── CONTRIBUTING.md
└── LICENSE
```

## Instalação Rápida

```bash
git clone https://github.com/allyxzs/archon-agent.git
cd archon-agent
python -m venv .venv
source .venv/bin/activate  # No Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Configure suas variáveis de ambiente (opcional — o Archon funciona em modo local/simulado sem chave de API):

```bash
cp .env.example .env
```

## Uso

### Via Python

```python
from archon import Archon, create_default_subagents

archon = Archon(subagents=create_default_subagents())
report = archon.run("Lançar um novo produto SaaS B2B no mercado brasileiro")

print(report.to_markdown())
```

### Via CLI

```bash
archon "Estruturar estratégia de expansão internacional para Q3"
python -m archon "Estruturar estratégia de expansão internacional para Q3"
archon --help
archon --version
```

Saída real medida (0.2.0):

```text
# Relatório Final — Archon

**Objetivo:** Lançar um novo produto SaaS B2B no mercado brasileiro

## Plano Executado e Delegações
- ✅ **T1 — Levantamento de Contexto e Requisitos** (Responsável: `ResearchAgent` | Tentativas: 1)
- ✅ **T2 — Análise Estratégica e Mapeamento de Riscos** (Responsável: `AnalystAgent` | Tentativas: 1)
- ✅ **T3 — Estruturação do Plano de Ação** (Responsável: `WriterAgent` | Tentativas: 1)
- ✅ **T4 — Revisão de Qualidade e Conformidade** (Responsável: `ReviewerAgent` | Tentativas: 1)

## Conclusão Consolidada
O Archon coordenou o objetivo **"Lançar um novo produto SaaS B2B no mercado brasileiro"**,
organizando o trabalho em 4 etapas especializadas. Ao final da supervisão, todas as
subtarefas foram concluídas e aprovadas pela supervisão.

## Métricas de Supervisão
- **Subtarefas planejadas**: 4
- **Subtarefas aprovadas**: 4
- **Taxa de aprovação**: 100%
- **Total de execuções/tentativas**: 4
```

### Executando os Exemplos

```bash
python examples/quickstart.py
python examples/failure_isolation.py  # T1 explode, é isolado como FAILED (❌) e T2 segue
```

## Configuração

A configuração agora é lida de verdade — antes o `config/archon.yaml` existia mas nenhum código o carregava. Precedência: padrões do código → `config/archon.yaml` → variáveis de ambiente. Valores inválidos geram um aviso no log e o padrão é usado.

| Origem | Opções |
|---|---|
| `config/archon.yaml` | `supervision.max_retries`, `supervision.min_output_length` |
| Ambiente | `ARCHON_MAX_RETRIES`, `ARCHON_LOG_LEVEL`, `ARCHON_LLM_PROVIDER` |
| CLI | `--max-retries N`, `--config caminho.yaml` |

```bash
# Exemplo: sem retentativas e log detalhado
ARCHON_MAX_RETRIES=0 ARCHON_LOG_LEVEL=DEBUG archon "Meu objetivo"

# Exemplo: outro arquivo de configuração
archon "Meu objetivo" --config ./minha-config.yaml
```

## Provedor de LLM

Por padrão o Archon roda em modo local/determinístico (`MockLLMClient`, sem custos e sem rede). Com um provedor compatível com a API OpenAI configurado, o LLM redige o parágrafo de **Recomendação Final** da síntese; sem chave, a execução falha com mensagem clara em vez de fingir que funcionou.

```bash
ARCHON_LLM_PROVIDER=openai_compatible
ARCHON_API_KEY=sua_chave_api_aqui
ARCHON_API_BASE_URL=https://api.openai.com/v1  # ou Ollama, OpenRouter, Gemini, ...
ARCHON_MODEL=gpt-4o-mini
```

## Testes

```bash
pytest -v        # 26 testes
ruff check src tests examples
ruff format --check src tests examples
```

## Novidades da 0.2.0

- **Configuração de verdade**: `config/archon.yaml` e as variáveis `ARCHON_MAX_RETRIES` / `ARCHON_LOG_LEVEL` passam a valer (antes eram ignoradas); `--config` e `--max-retries` na CLI.
- **LLM ligado de verdade**: `build_llm_client()` agora é chamado pelo `Archon`; com provedor real, o LLM redige a Recomendação Final (com fallback para o texto padrão se a API falhar).
- **Log visível**: aprovações (INFO) agora aparecem no terminal — antes só as rejeições chegavam.
- **Isolamento de falhas**: um subagente que levanta exceção não derruba mais a execução; a subtarefa vira FAILED e as demais continuam (veja `examples/failure_isolation.py`).
- **Síntese honesta**: só entregas aprovadas entram nos destaques; tarefas com falha mostram ❌ no relatório.
- **Fallback com aviso**: delegar para um agente sem a capacidade pedida agora registra um WARNING no log.
- **`python -m archon` funciona** (novo `__main__.py`) e a CLI devolve erro limpo (exit 2) para objetivo vazio, sem traceback.
- **CI com lint**: `ruff check` + `ruff format --check` no pipeline, além dos testes e do smoke test.

![Execução completa](assets/print-run.png)
![Falha isolada](assets/print-falhas.png)
![Ajuda e testes](assets/print-help-testes.png)

## Limites honestos

- O `Planner` sempre gera o mesmo plano fixo de 4 subtarefas (pesquisa → análise → redação → revisão); ele não decompõe o objetivo com LLM — o plano é um template.
- Os subagentes padrão são determinísticos e devolvem textos fixos; o LLM só redige a Recomendação Final quando um provedor real está configurado.
- A supervisão é heurística (tamanho mínimo da entrega e sucesso da execução), não avalia a qualidade real do conteúdo.
- Sem sandbox de processo: um subagente malicioso roda no mesmo processo do Archon.
- `prompts/` guarda os templates de referência; o código não os carrega em tempo de execução.
- O provedor `openai_compatible` não foi testado com uma chave real (sem rede externa no ambiente de verificação).

## Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE) para mais informações.
