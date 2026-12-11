"""Interface de linha de comando para o agente Archon."""

from __future__ import annotations

import argparse
import sys

from .orchestrator import Archon


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="archon",
        description="Archon — Agente de orquestração, delegação, planejamento e supervisão.",
    )
    parser.add_argument(
        "goal",
        type=str,
        help="Objetivo de alto nível a ser orquestrado pelo Archon.",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=None,
        help="Número máximo de retentativas supervisionadas por subtarefa "
        "(padrão: o valor de config/archon.yaml ou ARCHON_MAX_RETRIES).",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Caminho de um arquivo YAML de configuração (padrão: config/archon.yaml, se existir).",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="archon-agent 0.2.0",
    )
    args = parser.parse_args(argv)

    try:
        archon = Archon(max_retries=args.max_retries, config_path=args.config)
        report = archon.run(args.goal)
    except ValueError as exc:
        print(f"archon: erro: {exc}", file=sys.stderr)
        return 2
    print(report.to_markdown())
    return 0


if __name__ == "__main__":
    sys.exit(main())
