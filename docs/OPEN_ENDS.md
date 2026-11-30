# Open ends (decided not to build now, kept as options)

Status 29.11.2026. Decisions live in the team plan (Claude Doc "JupyILE prototype plan (Group 4)").

## Visualization

| Option | What it is | Status | Why not (yet) |
| --- | --- | --- | --- |
| **Graph under the cell** | Flowchart of the student's code (Mermaid), executed path highlighted, "Ablauf abspielen" | **Built (default view)** | Kai, 18.11: a graph under or next to the cell is easier than stepping inside the cell |
| **Stepper under the cell** | Python Tutor-style: current line, Back/Next, variable table, stdout | **Built (second view, toggle)** | Kept to compare with the graph in the pilot test |
| Stepping inside the cell editor | Highlight lines and show values directly in the code editor (CodeMirror decorations) | Open | Kai: "super hard"; editing the cell while it is decorated breaks easily |
| nbtutor | Existing line-by-line visualizer "inspired by Online Python Tutor" | Not used | Latest 2.0.3 (Apr 2022) installs via `jupyter nbextension` = classic Notebook, not JupyterLab 4. Good reference for the memory view |
| Python Tutor iframe (tutormagic / ipythontutor) | `%%tutor` magic embeds pythontutor.com | Not used | Sends student code to an external site; no link to our hints or logs |
| JupyterLab debugger | Built-in variables panel + breakpoints | Not used | Made for programmers, not beginners; no exercise context |
| Nassi-Shneiderman (Struktogramm) | Alternative to the flowchart | Open for design team | Flowchart chosen first; Struktogramm could be a third view |

## Help and hints

| Option | Status |
| --- | --- |
| Locked hints 1 → 2 → 3 (3 = solution), positive wording | Built |
| Student model decides when the hint button is offered (PFA, hand-set) | Built |
| Help-level setting Off / A little / Normal / A lot | Backend thresholds built; UI setting open |
| LLM wording for ALL hints ("humanised" hints, Kai 18.11) | Open; only wrong-output explanations use the LLM now |
| AST + LLM to find the closest solution (Kai's second way) | Open |
| Quiz based on the student's mistakes (Kai, short recording) | Open; Kai said a quiz after the exercises makes little sense |
| AFM-QT time terms in PFA | Open; `seconds_on_task` is already logged |

## Data

| Option | Status |
| --- | --- |
| Own logs (`~/.jupyile/attempts.jsonl`) | Built |
| DataShop "KC Modeling for Programming" (Kelly Rivers, Python, 2016) | To download by a team member with a DataShop login; then refit PFA |
| pyBKT baseline on the same logs | Open |
