"""Shared plotting and provenance for the error-analysis deliverables."""
import hashlib
import json
import platform
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

INK, BLUE, GREEN, ORANGE = "#19364c", "#416aad", "#008171", "#ce572b"


def configure_plots():
    installed = {f.name for f in font_manager.fontManager.ttflist}
    family = next((f for f in ("Microsoft YaHei", "Noto Sans CJK SC", "SimHei") if f in installed), "DejaVu Sans")
    plt.rcParams.update({"font.family": family, "font.size": 10, "axes.unicode_minus": False,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
        "axes.edgecolor": "#b0bdca", "text.color": INK, "axes.labelcolor": INK,
        "xtick.color": INK, "ytick.color": INK})


def save_figure(fig, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=300, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def provenance(path, inputs, settings, code_files=()):
    root = Path(__file__).resolve().parents[2]
    def record(p):
        p = Path(p).resolve()
        location = str(p.relative_to(root)) if p.is_relative_to(root) else p.name
        return {"path": location, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=False)
    payload = {"base_commit": revision.stdout.strip() if revision.returncode == 0 else None,
        "implementation": [record(p) for p in [Path(__file__), *code_files]],
        "python": platform.python_version(), "numpy": np.__version__,
        "pandas": pd.__version__, "matplotlib": matplotlib.__version__, "settings": settings,
        "inputs": [record(p) for p in inputs]}
    Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
