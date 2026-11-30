"""Click through the prototype like a student and save screenshots."""
import sys
from playwright.sync_api import sync_playwright

OUT = "/home/claude/jupyile/docs/screenshots"
URL = "http://localhost:8899/lab/tree/JupyILE_Demo.ipynb?token=t&reset"
THEME = sys.argv[1] if len(sys.argv) > 1 else "light"

SOL02 = "def summe_bis(n):\n    summe = 0\n    for i in range(1, n + 1):\n        summe = summe + i\n    return summe\n"
WRONG02 = "def summe_bis(n):\n    summe = 0\n    for i in range(n):\n        summe = summe + i\n    return summe\n"


def cell(page, idx):
    return page.locator(".jp-Notebook .jp-Cell").nth(idx)


def set_source(page, idx, text):
    c = cell(page, idx)
    c.locator(".cm-content").click()
    page.keyboard.press("Control+a")
    page.keyboard.press("Delete")
    # type line by line; the editor auto-indents, so strip leading spaces and re-indent with Home
    page.evaluate(
        """([i, t]) => {
        const nb = window.jupyterapp.shell.currentWidget.content;
        nb.widgets[i].model.sharedModel.setSource(t);
    }""",
        [idx, text],
    )


def check(page, idx):
    cell(page, idx).locator(".jp-InputPrompt").first.click()
    page.locator(".jp-NotebookPanel-toolbar [data-jp-item-name='jupyile-check'] button, .jp-NotebookPanel-toolbar [data-jp-item-name='jupyile-check']").first.click()
    cell(page, idx).locator(".jp-JupyILE-status").first.wait_for(timeout=60000)
    page.wait_for_timeout(800)


def shot(page, idx, name):
    cell(page, idx).scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    cell(page, idx).screenshot(path=f"{OUT}/{THEME}-{name}.png")


with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    page = b.new_page(viewport={"width": 1280, "height": 1000}, device_scale_factor=2)
    page.on("console", lambda m: print("console:", m.text) if m.type == "error" else None)
    page.goto(URL)
    page.add_init_script("localStorage.clear()")
    page.wait_for_selector(".jp-Notebook .jp-Cell", timeout=60000)
    page.wait_for_timeout(2000)
    page.evaluate("() => { window.jupyterapp = window.jupyterapp || null; }")
    if THEME == "dark":
        page.evaluate("() => window.jupyterapp.commands.execute('apputils:change-theme', {theme: 'JupyterLab Dark'})")
        page.wait_for_timeout(2500)
    # wait for kernel idle
    page.wait_for_selector(".jp-Notebook-ExecutionIndicator[data-status='idle'], .jp-Toolbar-kernelStatus", timeout=60000)
    page.wait_for_timeout(3000)

    # ex01: TypeError -> red box + hints
    check(page, 2)
    shot(page, 2, "01-error")
    cell(page, 2).locator(".jp-JupyILE-hintBtn").first.click()
    page.wait_for_timeout(500)
    shot(page, 2, "02-hint1")
    for label in ["Hinweis 2 anzeigen", "Hinweis 3 anzeigen"]:
        btn = cell(page, 2).get_by_role("button", name=label)
        if btn.count():
            btn.first.click()
            page.wait_for_timeout(400)
    shot(page, 2, "03-all-hints")

    # ex02 wrong output, no error -> amber explanation
    set_source(page, 4, WRONG02)
    check(page, 4)
    shot(page, 4, "04-wrong-output")

    # ex02 correct -> green, Ablauf ansehen, graph, stepper
    set_source(page, 4, SOL02)
    check(page, 4)
    shot(page, 4, "05-passed")
    cell(page, 4).get_by_role("button", name="Ablauf ansehen").first.click()
    page.wait_for_timeout(2500)
    shot(page, 4, "06-graph")
    cell(page, 4).get_by_role("button", name="Schritt für Schritt").first.click()
    page.wait_for_timeout(500)
    for _ in range(3):
        nxt = cell(page, 4).locator(".jp-JupyILE-navBtn.jp-mod-primary")
        if nxt.count():
            nxt.first.click()
            page.wait_for_timeout(300)
            print('badge:', cell(page, 4).locator('.jp-JupyILE-badge').first.inner_text())
    shot(page, 4, "07-stepper")
    b.close()
print("done")
