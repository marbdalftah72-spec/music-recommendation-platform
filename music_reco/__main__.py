"""Entry point for ``python -m music_reco``."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
