/**
 * The widget that sits UNDER an exercise cell and shows one check result.
 *
 * It is a Lumino widget that we insert into the cell's own layout (after the
 * output area, before the cell footer). It is NOT part of the notebook model,
 * so it is never saved into the .ipynb file and never touches the student's code.
 * Checking again replaces the content of the same widget.
 *
 * Layout (Sinem's design):
 *   status box (red / amber / green "Richtig")      [3 Hinweise] or [▶ Ablauf ansehen]
 *   PyTest Tutor panel with hints        (hidden until "Hinweise" is clicked)
 *   visualization card                   (hidden until "Ablauf ansehen" is clicked)
 *   "War das hilfreich?" feedback bar
 */

import { IMermaidManager } from '@jupyterlab/mermaid';
import { Widget } from '@lumino/widgets';

import { button, el, icon } from '../dom';
import { ERROR_SVG, SPINNER_SVG } from '../icons';
import { ICheckResult, LogEventFn } from '../types';
import { FeedbackBar } from './FeedbackBar';
import { FlowchartView } from './FlowchartView';
import { HintPanel } from './HintPanel';
import { StatusBox } from './StatusBox';
import { StepperView } from './StepperView';

let visualCounter = 0;

export class ResultWidget extends Widget {
  private _mermaid: IMermaidManager | null;
  private _log: LogEventFn;
  private _flow: FlowchartView | null = null;

  constructor(options: { mermaid: IMermaidManager | null; log: LogEventFn }) {
    super();
    this._mermaid = options.mermaid;
    this._log = options.log;
    this.addClass('jp-JupyILE-root');
    this.node.setAttribute('aria-label', 'JupyILE Prüf-Ergebnis');
  }

  /** Show a small "Wird geprüft …" line while the kernel works. */
  showLoading(): void {
    this._clear();
    const row = el('div', 'jp-JupyILE-loading');
    row.setAttribute('role', 'status');
    const spin = icon(SPINNER_SVG);
    spin.classList.add('jp-JupyILE-spin');
    row.append(spin, el('span', undefined, 'Wird geprüft …'));
    this.node.appendChild(row);
  }

  /** Show a problem that happened before we got a result (no kernel etc.). */
  showMessage(message: string): void {
    this._clear();
    const box = el('div', 'jp-JupyILE-status jp-JupyILE-status-error');
    box.setAttribute('role', 'alert');
    const i = icon(ERROR_SVG);
    i.classList.add('jp-JupyILE-statusIcon');
    const body = el('div', 'jp-JupyILE-statusBody');
    body.appendChild(el('div', 'jp-JupyILE-statusTitle', 'Prüfen hat nicht geklappt'));
    body.appendChild(el('p', 'jp-JupyILE-summary', message));
    box.append(i, body);
    this.node.appendChild(box);
  }

  /**
   * Render a full result from the kernel.
   * `code` is the cell source that was checked (for the "----> 3 ..." line).
   */
  showResult(result: ICheckResult, code: string): void {
    this._clear();
    const codeLines = code.split('\n');

    let hints: HintPanel | null = null;
    let visual: HTMLElement | null = null;

    // Team decision: visualization only when the code passed.
    if (result.status === 'passed' && result.visual) {
      visual = this._renderVisual(result);
    }

    const status = new StatusBox(result, {
      codeLines,
      onHintClick: () => {
        if (hints) {
          status.setHintsOpen(hints.toggle());
        }
      },
      onShowVisual: visual
        ? () => {
            visual!.hidden = !visual!.hidden;
            status.setVisualOpen(!visual!.hidden);
            if (visual!.hidden) {
              this._flow?.stop();
            }
          }
        : undefined
    });
    this.node.appendChild(status.node);

    if (result.hints.length > 0) {
      hints = new HintPanel(result, this._log);
      this.node.appendChild(hints.node);
    }
    if (visual) {
      visual.hidden = true; // design page 7: opens on "Ablauf ansehen"
      this.node.appendChild(visual);
    }
    status.setControls(hints?.id ?? null, visual?.id ?? null);

    // The positive summary on pass (the "Richtig" bar is short on purpose).
    if (result.status === 'passed' && result.summary) {
      this.node.appendChild(el('p', 'jp-JupyILE-passSummary', result.summary));
    }

    this.node.appendChild(new FeedbackBar(this._log).node);
  }

  /** The student edited the code after checking: dim the old result. */
  markStale(): void {
    if (this.node.classList.contains('jp-mod-stale') || !this.node.firstChild) {
      return;
    }
    this.addClass('jp-mod-stale');
    const note = el(
      'div',
      'jp-JupyILE-staleNote',
      'Du hast den Code geändert – klicke nochmal auf „Prüfen“.'
    );
    this.node.prepend(note);
  }

  dispose(): void {
    this._flow?.dispose();
    super.dispose();
  }

  private _clear(): void {
    this._flow?.dispose();
    this._flow = null;
    this.removeClass('jp-mod-stale');
    this.node.textContent = '';
  }

  /** Visualization card with the toggle "Graph | Schritt für Schritt". */
  private _renderVisual(result: ICheckResult): HTMLElement | null {
    const visual = result.visual!;
    const hasGraph = !!visual.flowchart;
    const hasSteps = !!visual.trace && visual.trace.steps.length > 0;
    if (!hasGraph && !hasSteps) {
      return null;
    }

    const card = el('section', 'jp-JupyILE-card jp-JupyILE-tutor jp-JupyILE-visual');
    card.id = `jp-JupyILE-visual-${++visualCounter}`;
    card.setAttribute('aria-label', 'So läuft dein Code');

    const header = el('header', 'jp-JupyILE-cardHeader');
    header.appendChild(
      el('h3', 'jp-JupyILE-cardTitle', `PyTest Tutor: ${visual.trace?.title ?? 'So läuft dein Code'}`)
    );
    const badge = el('span', 'jp-JupyILE-badge');
    badge.setAttribute('aria-live', 'polite');

    const graphPane = el('div', 'jp-JupyILE-pane');
    const stepsPane = el('div', 'jp-JupyILE-pane');
    if (hasGraph) {
      this._flow = new FlowchartView(visual.flowchart!, this._mermaid);
      graphPane.appendChild(this._flow.node);
    }
    let stepper: StepperView | null = null;
    if (hasSteps) {
      stepper = new StepperView(visual.trace!, label => {
        badge.textContent = label;
      });
      stepsPane.appendChild(stepper.node);
      stepper.goTo(0);
    }

    // The step badge belongs to the stepper (page 8), hide it on the graph.
    const show = (view: 'graph' | 'steps'): void => {
      graphPane.hidden = view !== 'graph';
      stepsPane.hidden = view !== 'steps';
      badge.hidden = view !== 'steps';
    };

    if (hasGraph && hasSteps) {
      const toggle = el('div', 'jp-JupyILE-segmented');
      toggle.setAttribute('role', 'group');
      toggle.setAttribute('aria-label', 'Ansicht wählen');
      const graphBtn = button('jp-JupyILE-segment', 'Graph');
      const stepsBtn = button('jp-JupyILE-segment', 'Schritt für Schritt');
      toggle.append(graphBtn, stepsBtn);
      header.appendChild(toggle);

      const select = (view: 'graph' | 'steps', log: boolean): void => {
        show(view);
        graphBtn.setAttribute('aria-pressed', String(view === 'graph'));
        stepsBtn.setAttribute('aria-pressed', String(view === 'steps'));
        if (view === 'steps') {
          this._flow?.stop();
        }
        if (log) {
          this._log({ event: 'view_switched', view });
        }
      };
      graphBtn.addEventListener('click', () => {
        if (graphPane.hidden) {
          select('graph', true);
        }
      });
      stepsBtn.addEventListener('click', () => {
        if (stepsPane.hidden) {
          select('steps', true);
        }
      });
      select('graph', false); // default per team decision: graph under the cell
    } else {
      show(hasGraph ? 'graph' : 'steps');
    }
    header.appendChild(badge);

    card.append(header, graphPane, stepsPane);
    return card;
  }
}
