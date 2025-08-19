import os
import sys

# Ensure src/ is importable when running CLI tools from project root
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
if os.path.isdir(SRC) and SRC not in sys.path:
	sys.path.insert(0, SRC)

