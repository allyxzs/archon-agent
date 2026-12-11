"""Archon: Agente de orquestração, delegação, planejamento e supervisão."""

from .config import ArchonConfig, load_config
from .llm import BaseLLMClient, MockLLMClient, OpenAICompatibleClient, build_llm_client
from .models import (
    ExecutionPlan,
    FinalReport,
    SubAgentResult,
    SubTask,
    SupervisionVerdict,
    TaskStatus,
)
from .orchestrator import Archon
from .subagents import (
    AnalystSubAgent,
    BaseSubAgent,
    ResearchSubAgent,
    ReviewerSubAgent,
    WriterSubAgent,
    create_default_subagents,
)

__all__ = [
    "Archon",
    "ArchonConfig",
    "BaseLLMClient",
    "BaseSubAgent",
    "MockLLMClient",
    "OpenAICompatibleClient",
    "ResearchSubAgent",
    "AnalystSubAgent",
    "WriterSubAgent",
    "ReviewerSubAgent",
    "build_llm_client",
    "create_default_subagents",
    "load_config",
    "ExecutionPlan",
    "FinalReport",
    "SubAgentResult",
    "SubTask",
    "SupervisionVerdict",
    "TaskStatus",
]
__version__ = "0.2.0"
