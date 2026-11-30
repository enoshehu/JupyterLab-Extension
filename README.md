# JupyILE – PyTest Tutor for JupyterLab (prototype 2.0)

Group 4, Praxisprojekt WS 2026/27, UDE. A JupyterLab 4 extension for Python beginners:
press **Prüfen** on an exercise cell and get

- **code fails** → red/amber box, locked hints 1 → 2 → 3 (3 = solution), positive "versuch es nochmal" wording
- **wrong output, no error** → amber box with an explanation from a local LLM (Ollama), fallback text without it
- **code runs** → green "Richtig", then **Ablauf ansehen**: a graph of your code under the cell (default) or Sinem's step-by-step view
- a PFA student model decides when the hint button is highlighted ("Brauchst du Hilfe?")
- every Check, hint unlock, view switch and feedback click is logged for refitting the model

Design: Sinem's Canva mockup v1 (`design/canva-v1/`), implemented as "2.0". Decisions and open ends: `docs/OPEN_ENDS.md`, interface: `CONTRACT.md`.

## Run it (Mac, ~5 minutes)

```bash
cd JupyterLab-Extension
python3 -m venv .venv && source .venv/bin/activate
pip install "jupyterlab>=4.2,<5"
pip install -e backend            # the checker (Python, runs in the kernel)
pip install dist/jupyile_lab-0.1.0-py3-none-any.whl   # the extension, prebuilt (no Node needed)
jupyter lab demo/JupyILE_Demo.ipynb
```

Click into an exercise cell → **Prüfen** in the notebook toolbar (or Cmd+Shift+Enter).

Optional LLM explanation for "wrong output, no error":
```bash
ollama pull llama3.2      # once; Ollama must be running
# JUPYILE_OLLAMA_MODEL=llama3.2 (default), JUPYILE_LLM=off disables it
```
Logs go to `~/.jupyile/attempts.jsonl` (change with `JUPYILE_LOG`).

## Develop

```bash
cd backend && python -m pytest -q                 # 39 tests
cd extension && jlpm install && jlpm build        # needs Node 18+
pip install -e . && jupyter labextension develop . --overwrite
python -m build --wheel --outdir ../dist .         # refresh the prebuilt wheel
```

## Layout

| Folder | What | Owner (proposal) |
| --- | --- | --- |
| `backend/` | Python package `jupyile`: Hichem's checker (adapted), exercises, tracer, flowchart, PFA, Ollama, logging | Hichem |
| `extension/` | TypeScript frontend: Prüfen button, result view, hints, graph, stepper, feedback | Enea |
| `backend/jupyile/exercises/` | 3 exercises (variables, for loop, if/elif) with tests, hints, solutions | Sinem, Fabian |
| `design/canva-v1/` | Sinem's Canva mockup, exported element by element | Sinem |
| `legacy/` | Hichem's original files, commit 8019cf8, untouched | – |
| `docs/screenshots/` | The prototype in JupyterLab, light and dark | – |

## Known limits

- PFA parameters are hand-set placeholders (failures lower the chance, rho = -0.25). Refit on logs / DataShop before claiming anything.
- The Ollama call has not run against a real model yet; the fallback text is tested.
- On pass, the student's code runs a second time inside the kernel for the trace (max 500 steps, 3 s).
- Product name: the UI says "PyTest Tutor" (design team), the package is `jupyile`. Pick one as a team.
