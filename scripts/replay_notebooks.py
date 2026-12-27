"""Execute only the five trusted, plain Python project notebooks in fresh interpreters."""
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
NAMES=["incrementality","week21_analysis","budget_optimization","forecasting","anomaly_detection"]


if __name__=="__main__":
    for name in NAMES:
        notebook=ROOT/"analysis"/(name+".ipynb")
        cells=json.loads(notebook.read_text(encoding="utf-8-sig"))["cells"]
        code="\n\n".join("".join(c["source"]) for c in cells if c["cell_type"]=="code")
        subprocess.run([sys.executable,"-X","utf8","-"],input=code,encoding="utf8",cwd=ROOT,check=True)
        print("PASS",name,flush=True)

