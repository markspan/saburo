# SPDX-License-Identifier: GPL-3.0-or-later
"""Make the model importable from the repository root."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
