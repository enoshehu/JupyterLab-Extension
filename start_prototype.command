#!/bin/bash
# Double-click in Finder: installs the prototype into ~/.jupyile-venv and starts JupyterLab.
set -e
cd "$(dirname "$0")"
echo "== JupyILE prototype 2.0 =="
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$c" >/dev/null; then PY=$(command -v "$c"); break; fi
done
echo "Python: $PY ($($PY --version))"
VENV="$HOME/.jupyile-venv"
[ -d "$VENV" ] || "$PY" -m venv "$VENV"
source "$VENV/bin/activate"
echo "Installing (first run takes ~1-2 min) ..."
pip install -q --upgrade pip
pip install -q "jupyterlab>=4.4,<5"
pip install -q --force-reinstall --no-deps dist/jupyile_lab-0.1.0-py3-none-any.whl
pip install -q -e backend
jupyter labextension list 2>&1 | grep jupyile || true
mkdir -p "$HOME/jupyile-demo"
[ -f "$HOME/jupyile-demo/JupyILE_Demo.ipynb" ] || cp demo/JupyILE_Demo.ipynb "$HOME/jupyile-demo/"
if command -v ollama >/dev/null; then echo "Ollama found: $(ollama list 2>/dev/null | tail -n +2 | awk '{print $1}' | tr '\n' ' ')"; else echo "Ollama not installed: wrong-output explanations use the fallback text."; fi
echo ""
echo "Open: http://localhost:8888/lab/tree/JupyILE_Demo.ipynb?token=jupyile"
jupyter lab --no-browser --port 8888 --ServerApp.token=jupyile --ServerApp.root_dir="$HOME/jupyile-demo"
