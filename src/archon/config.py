"""Configuração do Archon: arquivo YAML + variáveis de ambiente.

Ordem de precedência (do mais fraco ao mais forte):
1. valores padrão do código;
2. ``config/archon.yaml`` (procurado no diretório atual e, como reserva,
   ao lado do pacote instalado);
3. variáveis de ambiente ``ARCHON_MAX_RETRIES``, ``ARCHON_LOG_LEVEL`` e
   ``ARCHON_LLM_PROVIDER``.

Valores inválidos não derrubam a execução: um aviso vai para o log e o
valor padrão é usado.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

import yaml

logger = logging.getLogger("archon")

_VALID_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


@dataclass
class ArchonConfig:
    """Configuração efetiva de uma execução do Archon."""

    max_retries: int = 2
    min_output_length: int = 20
    log_level: str = "INFO"
    llm_provider: str = "mock"


def _read_int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        logger.warning("Variável %s inválida (%r); usando o padrão %d.", name, raw, default)
        return default


def _read_log_level_env(default: str) -> str:
    raw = os.getenv("ARCHON_LOG_LEVEL")
    if raw is None:
        return default
    level = raw.strip().upper()
    if level in _VALID_LOG_LEVELS:
        return level
    logger.warning("ARCHON_LOG_LEVEL inválido (%r); usando o padrão %s.", raw, default)
    return default


def _candidate_paths(path: str | Path | None) -> list[Path]:
    if path is not None:
        return [Path(path)]
    return [
        Path("config/archon.yaml"),
        Path(__file__).resolve().parents[2] / "config" / "archon.yaml",
    ]


def load_config(path: str | Path | None = None) -> ArchonConfig:
    """Carrega a configuração efetiva (YAML + ambiente)."""
    config = ArchonConfig()
    data: dict = {}

    for candidate in _candidate_paths(path):
        if candidate.is_file():
            try:
                with candidate.open(encoding="utf-8") as handle:
                    data = yaml.safe_load(handle) or {}
            except (OSError, yaml.YAMLError) as exc:
                logger.warning("Não foi possível ler %s (%s); usando padrões.", candidate, exc)
                data = {}
            break

    supervision = data.get("supervision", {}) if isinstance(data, dict) else {}
    if isinstance(supervision, dict):
        if isinstance(supervision.get("max_retries"), int):
            config.max_retries = supervision["max_retries"]
        if isinstance(supervision.get("min_output_length"), int):
            config.min_output_length = supervision["min_output_length"]

    config.max_retries = _read_int_env("ARCHON_MAX_RETRIES", config.max_retries)
    config.log_level = _read_log_level_env(config.log_level)
    provider = os.getenv("ARCHON_LLM_PROVIDER")
    if provider:
        config.llm_provider = provider.strip().lower()
    return config
