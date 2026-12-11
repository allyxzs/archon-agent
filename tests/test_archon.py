"""Testes automatizados para o agente Archon (compatível com pytest e unittest)."""

import unittest

from archon import (
    Archon,
    BaseSubAgent,
    ExecutionPlan,
    SubAgentResult,
    SubTask,
    TaskStatus,
    create_default_subagents,
)


class FlakySubAgent(BaseSubAgent):
    """Subagente que falha na primeira tentativa e entrega corretamente após feedback."""

    name = "FlakyAgent"
    capabilities = {"research"}

    def __init__(self) -> None:
        self.calls = 0

    def execute(
        self, subtask: SubTask, context: dict[str, str], feedback: str | None = None
    ) -> SubAgentResult:
        self.calls += 1
        if self.calls == 1:
            return SubAgentResult(subtask_id=subtask.id, agent_name=self.name, output="curto")
        return SubAgentResult(
            subtask_id=subtask.id,
            agent_name=self.name,
            output=f"Entrega revisada e completa após supervisão: {feedback}",
        )


class TestArchon(unittest.TestCase):
    def test_end_to_end_default_workflow(self) -> None:
        archon = Archon(subagents=create_default_subagents())
        report = archon.run("Criar estratégia de lançamento de produto")

        self.assertEqual(len(report.plan.subtasks), 4)
        self.assertTrue(all(task.status == TaskStatus.APPROVED for task in report.plan.subtasks))
        self.assertEqual(report.metrics["Subtarefas aprovadas"], 4)
        self.assertIn("Conclusão Consolidada", report.to_markdown())

    def test_supervision_retry_succeeds(self) -> None:
        flaky = FlakySubAgent()
        archon = Archon(subagents=[flaky], max_retries=2)
        plan = ExecutionPlan(
            goal="Testar supervisão",
            subtasks=[
                SubTask(
                    id="T1",
                    title="Pesquisa inicial",
                    description="Levantar dados",
                    required_capability="research",
                )
            ],
        )

        report = archon.run("Testar supervisão", custom_plan=plan)
        self.assertEqual(flaky.calls, 2)
        self.assertEqual(report.plan.subtasks[0].status, TaskStatus.APPROVED)
        self.assertEqual(report.plan.subtasks[0].attempts, 2)

    def test_detects_cyclic_dependencies(self) -> None:
        archon = Archon(subagents=create_default_subagents())
        cyclic_plan = ExecutionPlan(
            goal="Plano inválido",
            subtasks=[
                SubTask(
                    id="A",
                    title="A",
                    description="A",
                    required_capability="research",
                    dependencies=["B"],
                ),
                SubTask(
                    id="B",
                    title="B",
                    description="B",
                    required_capability="analysis",
                    dependencies=["A"],
                ),
            ],
        )
        with self.assertRaises(ValueError):
            archon.run("Plano inválido", custom_plan=cyclic_plan)

    def test_rejects_empty_goal(self) -> None:
        archon = Archon()
        with self.assertRaises(ValueError):
            archon.run("   ")


if __name__ == "__main__":
    unittest.main()


class FakeRealLLMClient:
    """Cliente 'real' de mentirinha: prova que a síntese usa o LLM."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        return "Recomendação redigida pelo LLM de verdade."


class ExplodingSubAgent(BaseSubAgent):
    """Subagente que sempre explode: prova o isolamento de falhas."""

    name = "BoomAgent"
    capabilities = {"research"}

    def execute(
        self, subtask: SubTask, context: dict[str, str], feedback: str | None = None
    ) -> SubAgentResult:
        raise RuntimeError("kaboom interno")


class NoCapabilitySubAgent(BaseSubAgent):
    """Subagente sem a capacidade pedida: prova o fallback com aviso."""

    name = "NoCapAgent"
    capabilities = {"other"}

    def execute(
        self, subtask: SubTask, context: dict[str, str], feedback: str | None = None
    ) -> SubAgentResult:
        return SubAgentResult(
            subtask_id=subtask.id,
            agent_name=self.name,
            output="Entrega genérica longa o suficiente para passar na supervisão.",
        )


class TestConfig(unittest.TestCase):
    def test_defaults_sem_arquivo(self) -> None:
        from archon.config import load_config

        cfg = load_config("/caminho/que/nao/existe.yaml")
        self.assertEqual(cfg.max_retries, 2)
        self.assertEqual(cfg.min_output_length, 20)
        self.assertEqual(cfg.log_level, "INFO")
        self.assertEqual(cfg.llm_provider, "mock")

    def test_valores_do_yaml(self) -> None:
        import tempfile
        from pathlib import Path

        from archon.config import load_config

        cfg_file = Path(tempfile.mkdtemp()) / "archon.yaml"
        cfg_file.write_text(
            "supervision:\n  max_retries: 0\n  min_output_length: 5\n",
            encoding="utf-8",
        )
        cfg = load_config(cfg_file)
        self.assertEqual(cfg.max_retries, 0)
        self.assertEqual(cfg.min_output_length, 5)

    def test_env_sobrepoe_yaml(self) -> None:
        import os
        import tempfile
        from pathlib import Path
        from unittest import mock

        from archon.config import load_config

        cfg_file = Path(tempfile.mkdtemp()) / "archon.yaml"
        cfg_file.write_text("supervision:\n  max_retries: 1\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"ARCHON_MAX_RETRIES": "3"}):
            self.assertEqual(load_config(cfg_file).max_retries, 3)

    def test_env_invalido_usa_padrao(self) -> None:
        import os
        from unittest import mock

        from archon.config import load_config

        env = {"ARCHON_MAX_RETRIES": "abc", "ARCHON_LOG_LEVEL": "NIVEL"}
        with mock.patch.dict(os.environ, env):
            cfg = load_config("/caminho/que/nao/existe.yaml")
            self.assertEqual(cfg.max_retries, 2)
            self.assertEqual(cfg.log_level, "INFO")

    def test_yaml_corrompido_usa_padrao(self) -> None:
        import tempfile
        from pathlib import Path

        from archon.config import load_config

        cfg_file = Path(tempfile.mkdtemp()) / "archon.yaml"
        cfg_file.write_text("supervision: [isto não é um mapa válido\n", encoding="utf-8")
        cfg = load_config(cfg_file)
        self.assertEqual(cfg.max_retries, 2)


class TestLLMWiring(unittest.TestCase):
    def test_archon_padrao_usa_mock(self) -> None:
        from archon.llm import MockLLMClient

        archon = Archon()
        self.assertIsInstance(archon.llm_client, MockLLMClient)

    def test_provedor_desconhecido_erro(self) -> None:
        from archon.llm import build_llm_client

        with self.assertRaises(ValueError):
            build_llm_client("provedor_inexistente")

    def test_openai_sem_chave_erro(self) -> None:
        import os
        from unittest import mock

        from archon.llm import OpenAICompatibleClient

        with mock.patch.dict(os.environ, {"ARCHON_API_KEY": ""}):
            client = OpenAICompatibleClient(api_key="")
            with self.assertRaises(ValueError):
                client.generate("sys", "user")

    def test_sintese_usa_llm_real(self) -> None:
        from archon.synthesizer import Synthesizer

        synth = Synthesizer(llm_client=FakeRealLLMClient())
        plan = ExecutionPlan(goal="g", subtasks=[])
        report = synth.synthesize(plan, {})
        self.assertIn("Recomendação redigida pelo LLM de verdade.", report.conclusion)

    def test_sintese_mock_mantem_padrao(self) -> None:
        from archon.llm import MockLLMClient
        from archon.synthesizer import Synthesizer

        synth = Synthesizer(llm_client=MockLLMClient())
        report = synth.synthesize(ExecutionPlan(goal="g", subtasks=[]), {})
        self.assertIn("prontos para execução imediata", report.conclusion)

    def test_sintese_llm_quebrado_cai_para_padrao(self) -> None:
        from archon.synthesizer import Synthesizer

        class BrokenClient:
            def generate(self, system_prompt: str, user_prompt: str) -> str:
                raise ConnectionError("sem rede")

        synth = Synthesizer(llm_client=BrokenClient())
        report = synth.synthesize(ExecutionPlan(goal="g", subtasks=[]), {})
        self.assertIn("prontos para execução imediata", report.conclusion)


class TestFailureIsolation(unittest.TestCase):
    def test_subagente_que_explode_nao_mata_a_execucao(self) -> None:
        plan = ExecutionPlan(
            goal="probe",
            subtasks=[
                SubTask(id="T1", title="Explode", description="d", required_capability="research"),
                SubTask(
                    id="T2",
                    title="Depois",
                    description="d",
                    required_capability="analysis",
                    dependencies=["T1"],
                ),
            ],
        )
        archon = Archon(
            subagents=[ExplodingSubAgent(), *create_default_subagents()],
            max_retries=0,
        )
        report = archon.run("probe", custom_plan=plan)
        self.assertEqual(report.plan.subtasks[0].status, TaskStatus.FAILED)
        self.assertEqual(report.plan.subtasks[1].status, TaskStatus.APPROVED)

    def test_falha_fora_dos_destaques_e_com_icone_errado(self) -> None:
        plan = ExecutionPlan(
            goal="probe",
            subtasks=[
                SubTask(id="T1", title="Explode", description="d", required_capability="research"),
            ],
        )
        archon = Archon(subagents=[ExplodingSubAgent()], max_retries=0)
        report = archon.run("probe", custom_plan=plan)
        self.assertNotIn("Explode", report.conclusion.split("### Síntese Integrada")[1])
        markdown = report.to_markdown()
        self.assertIn("❌ **T1 — Explode**", markdown)

    def test_icone_aprovado(self) -> None:
        archon = Archon(subagents=create_default_subagents())
        report = archon.run("Objetivo de teste")
        self.assertIn("✅ **T1 —", report.to_markdown())


class TestDelegatorFallback(unittest.TestCase):
    def test_fallback_avisa_no_log(self) -> None:
        from archon.delegator import Delegator

        delegator = Delegator([NoCapabilitySubAgent()])
        task = SubTask(id="T1", title="t", description="d", required_capability="research")
        with self.assertLogs("archon", level="WARNING") as logs:
            delegator.select_agent(task)
        self.assertTrue(any("fallback" in line for line in logs.output))


class TestLogging(unittest.TestCase):
    def test_aprovacao_gera_log_info(self) -> None:
        archon = Archon(subagents=create_default_subagents())
        with self.assertLogs("archon", level="INFO") as logs:
            archon.run("Objetivo de teste")
        self.assertTrue(any("aprovada" in line for line in logs.output))


class TestCLI(unittest.TestCase):
    def test_help_sai_zero(self) -> None:
        import subprocess
        import sys

        proc = subprocess.run(
            [sys.executable, "-m", "archon", "--help"],
            capture_output=True,
            text=True,
            cwd=".",
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("archon", proc.stdout)

    def test_modulo_direto_funciona(self) -> None:
        import subprocess
        import sys

        proc = subprocess.run(
            [sys.executable, "-m", "archon", "Teste via python -m"],
            capture_output=True,
            text=True,
            cwd=".",
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("Relatório Final", proc.stdout)

    def test_objetivo_vazio_sai_2_sem_traceback(self) -> None:
        import subprocess
        import sys

        proc = subprocess.run(
            [sys.executable, "-m", "archon", ""],
            capture_output=True,
            text=True,
            cwd=".",
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("não pode estar vazio", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)

    def test_max_retries_zero_executa_uma_vez(self) -> None:
        import subprocess
        import sys

        proc = subprocess.run(
            [sys.executable, "-m", "archon", "Teste", "--max-retries", "0"],
            capture_output=True,
            text=True,
            cwd=".",
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("Tentativas: 1", proc.stdout)


class TestPlannerOrder(unittest.TestCase):
    def test_ordem_topologica_mesmo_embaralhada(self) -> None:
        from archon.orchestrator import Archon as ArchonClass

        tasks = [
            SubTask(
                id="T4",
                title="4",
                description="d",
                required_capability="review",
                dependencies=["T3"],
            ),
            SubTask(
                id="T2",
                title="2",
                description="d",
                required_capability="analysis",
                dependencies=["T1"],
            ),
            SubTask(
                id="T3",
                title="3",
                description="d",
                required_capability="writing",
                dependencies=["T1", "T2"],
            ),
            SubTask(id="T1", title="1", description="d", required_capability="research"),
        ]
        ordered = ArchonClass._resolve_execution_order(tasks)
        self.assertEqual([t.id for t in ordered], ["T1", "T2", "T3", "T4"])

    def test_dependencia_inexistente_erro(self) -> None:
        archon = Archon(subagents=create_default_subagents())
        plan = ExecutionPlan(
            goal="g",
            subtasks=[
                SubTask(
                    id="T1",
                    title="t",
                    description="d",
                    required_capability="research",
                    dependencies=["TX"],
                ),
            ],
        )
        with self.assertRaises(ValueError):
            archon.run("g", custom_plan=plan)
