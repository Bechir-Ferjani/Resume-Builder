#!/usr/bin/env python3
"""Entry point:  python resume.py <command>   (run `python resume.py -h` for help)."""

import sys

if sys.version_info < (3, 11):
    sys.exit("Python 3.11+ is required.")

from builder.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
