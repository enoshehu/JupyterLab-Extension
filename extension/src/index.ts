/**
 * JupyILE frontend plugin.
 *
 * What it adds to JupyterLab:
 *  - command `jupyile:check`  ("Prüfen"): checks the active exercise cell
 *      * button in the cell toolbar (only visible on exercise cells),
 *      * button in the notebook toolbar (always visible, disabled elsewhere),
 *      * shortcut Ctrl/Cmd + Shift + Enter.
 *    (Buttons and shortcut are declared in schema/plugin.json.)
 *  - command `jupyile:demo-results`: shows the fixture results under the
 *    active cell without a backend (for development and screenshots).
 *
 * An "exercise cell" is a code cell whose metadata contains
 * `{"jupyile": {"exercise_id": "..."}}` (see CONTRACT.md).
 */

import {
  JupyterFrontEnd,
  JupyterFrontEndPlugin
} from '@jupyterlab/application';
import { ICommandPalette, Notification } from '@jupyterlab/apputils';
import { Cell, CodeCell } from '@jupyterlab/cells';
import { IMermaidManager } from '@jupyterlab/mermaid';
import { INotebookTracker, NotebookPanel } from '@jupyterlab/notebook';
import { checkIcon } from '@jupyterlab/ui-components';
import { PanelLayout, Widget } from '@lumino/widgets';

import { DEMO_RESULTS } from './demo';
import { logEvent, runCheck } from './kernel';
import { ICheckPayload, IEventPayload, LogEventFn } from './types';
import { ResultWidget } from './widgets/ResultWidget';

const PLUGIN_ID = 'jupyile:plugin';

namespace CommandIDs {
  export const check = 'jupyile:check';
  export const demo = 'jupyile:demo-results';
}

/** Fixed for the prototype (CONTRACT.md). */
const STUDENT_ID = 's_local';

/** Read the exercise id from the cell metadata, or null if it is no exercise. */
function exerciseIdOf(cell: Cell | null | undefined): string | null {
  if (!cell || !(cell instanceof CodeCell)) {
    return null;
  }
  const meta = cell.model.getMetadata('jupyile') as
    | { exercise_id?: unknown }
    | undefined;
  return meta && typeof meta.exercise_id === 'string' ? meta.exercise_id : null;
}

/**
 * Remembers when the student first looked at / edited each cell in this
 * browser session, so we can send `seconds_on_task`.
 */
class TaskTimer {
  private _start = new Map<string, number>();

  touch(cell: Cell | null | undefined): void {
    if (cell && !this._start.has(cell.model.id)) {
      this._start.set(cell.model.id, Date.now());
    }
  }

  secondsFor(cell: Cell): number {
    this.touch(cell);
    return Math.round((Date.now() - this._start.get(cell.model.id)!) / 1000);
  }
}

/** One ResultWidget per cell, created on demand. */
const resultWidgets = new WeakMap<Cell, Widget>();

/**
 * Put `widget` under the cell: into the cell's own layout, right after the
 * output area and before the (normally empty) cell footer.
 * If the cell already has a JupyILE widget, it is replaced.
 */
function attachUnderCell(cell: Cell, widget: Widget): void {
  const layout = cell.layout as PanelLayout;
  const old = resultWidgets.get(cell);
  if (old && !old.isDisposed) {
    old.dispose(); // also removes it from the layout
  }
  const footerIndex = layout.widgets.findIndex(w =>
    w.hasClass('jp-CellFooter')
  );
  const index = footerIndex >= 0 ? footerIndex : layout.widgets.length;
  layout.insertWidget(index, widget);
  resultWidgets.set(cell, widget);

  // When the student edits the code, dim the old result.
  const onChange = (_: unknown, change: { sourceChange?: unknown }): void => {
    if (change.sourceChange && widget instanceof ResultWidget) {
      widget.markStale();
    }
  };
  cell.model.sharedModel.changed.connect(onChange);
  widget.disposed.connect(() =>
    cell.model.sharedModel.changed.disconnect(onChange)
  );
}

const plugin: JupyterFrontEndPlugin<void> = {
  id: PLUGIN_ID,
  description: 'JupyILE: hints and visualizations for Python beginners',
  autoStart: true,
  requires: [INotebookTracker],
  optional: [IMermaidManager, ICommandPalette],
  activate: (
    app: JupyterFrontEnd,
    tracker: INotebookTracker,
    mermaid: IMermaidManager | null,
    palette: ICommandPalette | null
  ) => {
    const { commands } = app;
    const timer = new TaskTimer();

    // --- seconds_on_task: start the clock when a cell is first focused ------
    tracker.activeCellChanged.connect((_, cell) => {
      timer.touch(cell);
      // Cell toolbar buttons re-check isVisible/isEnabled on this signal.
      commands.notifyCommandChanged(CommandIDs.check);
    });
    tracker.currentChanged.connect(() =>
      commands.notifyCommandChanged(CommandIDs.check)
    );

    const activeExercise = (): {
      panel: NotebookPanel;
      cell: CodeCell;
      exerciseId: string;
    } | null => {
      const panel = tracker.currentWidget;
      const cell = panel?.content.activeCell;
      const exerciseId = exerciseIdOf(cell);
      if (!panel || !cell || !exerciseId) {
        return null;
      }
      return { panel, cell: cell as CodeCell, exerciseId };
    };

    /** Build a log function bound to one notebook + exercise. */
    const makeLogger =
      (panel: NotebookPanel, exerciseId: string): LogEventFn =>
      event => {
        const payload: IEventPayload = {
          student_id: STUDENT_ID,
          exercise_id: exerciseId,
          ...event
        };
        logEvent(panel.sessionContext.session?.kernel, payload);
      };

    // --- the "Prüfen" command ----------------------------------------------
    commands.addCommand(CommandIDs.check, {
      label: 'Prüfen',
      caption: 'Diese Aufgabe prüfen (Strg/Cmd + Umschalt + Enter)',
      icon: checkIcon,
      // In the cell toolbar the button only appears on exercise cells.
      // In the notebook toolbar (args.toolbar === 'notebook') it is always
      // visible but disabled when the active cell is not an exercise.
      isVisible: args =>
        args?.toolbar === 'notebook' ? true : activeExercise() !== null,
      isEnabled: () => activeExercise() !== null,
      execute: async () => {
        const target = activeExercise();
        if (!target) {
          Notification.info(
            'Diese Zelle ist keine JupyILE-Aufgabe. Klicke in eine Aufgaben-Zelle und dann auf „Prüfen“.',
            { autoClose: 4000 }
          );
          return;
        }
        const { panel, cell, exerciseId } = target;

        let widget = resultWidgets.get(cell);
        if (!(widget instanceof ResultWidget) || widget.isDisposed) {
          widget = new ResultWidget({
            mermaid,
            log: makeLogger(panel, exerciseId)
          });
          attachUnderCell(cell, widget);
        }
        const resultWidget = widget as ResultWidget;
        resultWidget.showLoading();

        const payload: ICheckPayload = {
          exercise_id: exerciseId,
          code: cell.model.sharedModel.getSource(),
          student_id: STUDENT_ID,
          seconds_on_task: timer.secondsFor(cell),
          help_level: 'normal' // setting UI comes later (CONTRACT.md)
        };

        // Make sure a kernel is (being) started before asking it.
        await panel.sessionContext.ready;
        const outcome = await runCheck(
          panel.sessionContext.session?.kernel,
          payload
        );
        if (resultWidget.isDisposed) {
          return; // cell was deleted meanwhile, or a newer check replaced it
        }
        if (outcome.ok) {
          resultWidget.showResult(outcome.result, payload.code);
        } else {
          resultWidget.showMessage(outcome.message);
        }
      }
    });

    // --- dev-only: show fixture results without a backend --------------------
    commands.addCommand(CommandIDs.demo, {
      label: 'JupyILE: Demo-Ergebnisse anzeigen (Entwicklung)',
      caption:
        'Zeigt Beispiel-Ergebnisse aus fixtures/sample_results.json unter der aktiven Zelle. ' +
        'Optional: args {"index": 0|1|2}',
      isEnabled: () => !!tracker.activeCell,
      execute: args => {
        const cell = tracker.activeCell;
        if (!cell) {
          return;
        }
        // Demo mode: log to the browser console instead of the kernel.
        const log: LogEventFn = e => console.info('jupyile demo event', e);
        const index = typeof args?.index === 'number' ? args.index : null;
        const results =
          index !== null ? [DEMO_RESULTS[index]].filter(Boolean) : DEMO_RESULTS;

        // Fixtures may carry "_demo_code" so the error arrow line matches.
        const codeFor = (r: (typeof results)[number]): string =>
          (r as { _demo_code?: string })._demo_code ??
          cell.model.sharedModel.getSource();

        if (results.length === 1) {
          const w = new ResultWidget({ mermaid, log });
          w.showResult(results[0], codeFor(results[0]));
          attachUnderCell(cell, w);
          return;
        }
        // Several results: stack them in a simple container.
        const container = new Widget();
        container.addClass('jp-JupyILE-demoStack');
        const stack = new PanelLayout();
        container.layout = stack;
        for (const r of results) {
          const w = new ResultWidget({ mermaid, log });
          w.showResult(r, codeFor(r));
          stack.addWidget(w);
        }
        attachUnderCell(cell, container);
      }
    });

    if (palette) {
      palette.addItem({ command: CommandIDs.check, category: 'JupyILE' });
      palette.addItem({ command: CommandIDs.demo, category: 'JupyILE' });
    }

    console.log('JupyterLab extension jupyile is activated!');
  }
};

export default plugin;
