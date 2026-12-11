"""Permite executar o Archon como módulo: ``python -m archon "objetivo"``."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
