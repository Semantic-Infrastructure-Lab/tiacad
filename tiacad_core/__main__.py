"""
TiaCAD entry point for python -m tiacad_core

Allows running: python -m tiacad_core build plate.tiacad
"""

import sys
from .cli import main

if __name__ == '__main__':
    sys.exit(main())
