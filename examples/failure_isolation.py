"""Exemplo: um subagente que explode não derruba a orquestração (0.2.0).

Rode a partir da raiz do repositório, com o pacote instalado:

    python examples/failure_isolation.py

O BoomAgent levanta RuntimeError em T1. O Archon isola a falha, marca T1
como FAILED (❌) e segue para T2, que é aprovada normalmente.
"""

from archon import (
    Archon,
    BaseSubAgent,
    ExecutionPlan,
    SubTask,
    create_default_subagents,
)


class BoomAgent(BaseSubAgent):
    name = "BoomAgent"
    capabilities = {"research"}

    def execute(self, subtask, context, feedback=None):
        raise RuntimeError("kaboom interno")


def main() -> None:
    plan = ExecutionPlan(
        goal="Lançar um novo produto",
        subtasks=[
            SubTask(
                id="T1",
                title="Explode",
                description="d",
                required_capability="research",
            ),
            SubTask(
                id="T2",
                title="Depois",
                description="d",
                required_capability="analysis",
                dependencies=["T1"],
            ),
        ],
    )
    archon = Archon(subagents=[BoomAgent(), *create_default_subagents()], max_retries=0)
    report = archon.run("Lançar um novo produto", custom_plan=plan)
    print(report.to_markdown())


if __name__ == "__main__":
    main()
