"""Módulo de síntese e apresentação de conclusão do Archon."""

from __future__ import annotations

import logging

from .llm import BaseLLMClient, MockLLMClient
from .models import ExecutionPlan, FinalReport, SubAgentResult, TaskStatus

logger = logging.getLogger("archon")

_DEFAULT_RECOMMENDATION = (
    "Os resultados estão consolidados e prontos para execução imediata com governança contínua."
)


class Synthesizer:
    """Consolida os resultados aprovados de todos os subagentes em uma conclusão final."""

    def __init__(self, llm_client: BaseLLMClient | None = None) -> None:
        self.llm_client = llm_client

    def _final_recommendation(self, plan: ExecutionPlan) -> str:
        """Recomendação final: do LLM quando há provedor real, senão o padrão.

        No modo local (MockLLMClient) a síntese é determinística e não chama
        nenhuma API; com um provedor real configurado, o LLM redige o parágrafo.
        """
        client = self.llm_client
        if client is None or isinstance(client, MockLLMClient):
            return _DEFAULT_RECOMMENDATION
        try:
            return client.generate(
                system_prompt=(
                    "Você é o Archon, agente de síntese executiva. "
                    "Escreva um parágrafo curto com a recomendação final."
                ),
                user_prompt=(
                    f"Objetivo: {plan.goal}\n"
                    "Entregas aprovadas: "
                    + "; ".join(t.title for t in plan.subtasks if t.status == TaskStatus.APPROVED)
                ),
            ).strip()
        except Exception as exc:  # noqa: BLE001 - síntese não pode derrubar o relatório
            logger.warning(
                "LLM indisponível para a síntese (%s); usando recomendação padrão.",
                exc,
            )
            return _DEFAULT_RECOMMENDATION

    def synthesize(self, plan: ExecutionPlan, results: dict[str, SubAgentResult]) -> FinalReport:
        approved_count = sum(1 for t in plan.subtasks if t.status == TaskStatus.APPROVED)
        total_count = len(plan.subtasks)
        total_attempts = sum(t.attempts for t in plan.subtasks)

        highlights = []
        for task in plan.subtasks:
            if task.status != TaskStatus.APPROVED:
                continue
            res = results.get(task.id)
            if res:
                highlights.append(f"- **{task.title}** ({res.agent_name}): {res.output}")

        status_summary = (
            "todas as subtarefas foram concluídas e aprovadas pela supervisão"
            if approved_count == total_count
            else f"{approved_count} de {total_count} subtarefas foram aprovadas"
        )

        highlights_block = "\n".join(highlights)
        conclusion = (
            f'O Archon coordenou o objetivo **"{plan.goal}"**, organizando o trabalho em '
            f"{total_count} etapas especializadas. Ao final da supervisão, {status_summary}.\n\n"
            f"### Síntese Integrada\n{highlights_block}\n\n"
            f"### Recomendação Final\n"
            f"{self._final_recommendation(plan)}"
        )

        metrics = {
            "Subtarefas planejadas": total_count,
            "Subtarefas aprovadas": approved_count,
            "Taxa de aprovação": f"{(approved_count / total_count) * 100:.0f}%"
            if total_count
            else "0%",
            "Total de execuções/tentativas": total_attempts,
        }

        return FinalReport(
            goal=plan.goal,
            plan=plan,
            results=results,
            conclusion=conclusion,
            metrics=metrics,
        )
