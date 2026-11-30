/**
 * "Schritt für Schritt" view, built like Sinem's design page 8 ("Zustand B"):
 *
 *   +- Code (aktuelle Zeile markiert) -+  +- Variablen jetzt --+
 *   | 1  summe = 0                     |  | Name   | Wert      |
 *   | 2  for i in range(1, 4):         |  | i      | 2         |
 *   | 3    summe = summe + i   <- blue |  | summe  | 1         |
 *   +----------------------------------+  +--------------------+
 *   Durchlauf 2 von 3: i ist jetzt 2. Gleich wird 1 + 2 gerechnet.
 *   [Zurück]                                          [Weiter]
 *
 * The badge "Schritt 4 von 8" sits in the card header; the stepper reports
 * it through the `onStep` callback.
 *
 * Each trace step describes the state BEFORE the line runs
 * (that is how sys.settrace "line" events work).
 */

import { button, el } from '../dom';
import { ITrace, ITraceStep } from '../types';

export class StepperView {
  readonly node: HTMLElement;

  private _trace: ITrace;
  private _index = 0;
  private _stdout: string[]; // output so far, one entry per step
  private _onStep: (label: string) => void;

  private _lineEls: HTMLElement[] = [];
  private _varsBody: HTMLElement;
  private _narration: HTMLElement;
  private _stdoutBox: HTMLElement;
  private _stdoutEl: HTMLElement;
  private _prevBtn: HTMLButtonElement;
  private _nextBtn: HTMLButtonElement;

  constructor(trace: ITrace, onStep: (label: string) => void) {
    this._trace = trace;
    this._onStep = onStep;
    this._stdout = StepperView.cumulativeStdout(trace);
    this.node = el('div', 'jp-JupyILE-stepper');

    const columns = el('div', 'jp-JupyILE-stepperCols');

    // Left panel: code listing.
    const codePanel = el('div', 'jp-JupyILE-panel');
    codePanel.appendChild(
      el('div', 'jp-JupyILE-subTitle', 'Code (aktuelle Zeile markiert)')
    );
    const code = el('ol', 'jp-JupyILE-listing');
    code.setAttribute('aria-label', 'Dein Code');
    trace.code_lines.forEach((text, i) => {
      const li = el('li', 'jp-JupyILE-listingLine');
      li.appendChild(el('span', 'jp-JupyILE-lineNo', String(i + 1)));
      // Keep at least a space so empty lines keep their height.
      li.appendChild(el('code', 'jp-JupyILE-lineText', text || ' '));
      code.appendChild(li);
      this._lineEls.push(li);
    });
    codePanel.appendChild(code);
    columns.appendChild(codePanel);

    // Right panel: variable table.
    const varsPanel = el('div', 'jp-JupyILE-panel');
    varsPanel.appendChild(el('div', 'jp-JupyILE-subTitle', 'Variablen jetzt'));
    const table = el('table', 'jp-JupyILE-varTable');
    const head = el('thead');
    const headRow = el('tr');
    headRow.append(el('th', undefined, 'Name'), el('th', undefined, 'Wert'));
    head.appendChild(headRow);
    this._varsBody = el('tbody');
    table.append(head, this._varsBody);
    varsPanel.appendChild(table);
    columns.appendChild(varsPanel);
    this.node.appendChild(columns);

    // Printed output so far (only shown when the code printed something).
    this._stdoutBox = el('div', 'jp-JupyILE-stdoutBox');
    this._stdoutBox.appendChild(el('div', 'jp-JupyILE-subTitle', 'Ausgabe bisher'));
    this._stdoutEl = el('pre', 'jp-JupyILE-code jp-JupyILE-stdout');
    this._stdoutBox.appendChild(this._stdoutEl);
    this._stdoutBox.hidden = !this._stdout.some(s => s.length > 0);
    this.node.appendChild(this._stdoutBox);

    // Narration sentence.
    this._narration = el('p', 'jp-JupyILE-narration');
    this._narration.setAttribute('aria-live', 'polite');
    this.node.appendChild(this._narration);

    // Zurück (left) ... Weiter (right, bold border).
    const nav = el('div', 'jp-JupyILE-stepNav');
    this._prevBtn = button('jp-JupyILE-navBtn', 'Zurück', {
      ariaLabel: 'Vorheriger Schritt'
    });
    this._nextBtn = button('jp-JupyILE-navBtn jp-mod-primary', 'Weiter', {
      ariaLabel: 'Nächster Schritt'
    });
    nav.append(this._prevBtn, this._nextBtn);
    this.node.appendChild(nav);

    if (trace.truncated) {
      this.node.appendChild(
        el(
          'p',
          'jp-JupyILE-muted',
          'Hinweis: Es werden nur die ersten Schritte gezeigt (sehr viele Schritte).'
        )
      );
    }

    this._prevBtn.addEventListener('click', () => this.goTo(this._index - 1));
    this._nextBtn.addEventListener('click', () => this.goTo(this._index + 1));
    // Arrow keys work when focus is anywhere inside the stepper.
    this.node.addEventListener('keydown', (e: KeyboardEvent) => {
      if (e.key === 'ArrowLeft') {
        this.goTo(this._index - 1);
        e.preventDefault();
      } else if (e.key === 'ArrowRight') {
        this.goTo(this._index + 1);
        e.preventDefault();
      }
    });
  }

  /** Header badge text for the current step, e.g. "Schritt 4 von 8". */
  get label(): string {
    const n = this._trace.steps.length;
    return n === 0 ? 'Keine Schritte' : `Schritt ${this._index + 1} von ${n}`;
  }

  /**
   * The contract does not say whether `stdout` is "output of this step" or
   * "all output so far". We accept both: if every value starts with the
   * previous one it is already cumulative, otherwise we add the pieces up.
   */
  static cumulativeStdout(trace: ITrace): string[] {
    const raw = trace.steps.map(s => s.stdout ?? '');
    const isCumulative = raw.every((s, i) => i === 0 || s.startsWith(raw[i - 1]));
    if (isCumulative) {
      return raw;
    }
    const result: string[] = [];
    let soFar = '';
    for (const piece of raw) {
      soFar += piece;
      result.push(soFar);
    }
    return result;
  }

  /** Use the backend's sentence; otherwise build a simple one. */
  static narrationFor(step: ITraceStep, prev: ITraceStep | null): string {
    if (step.narration) {
      return step.narration;
    }
    let text = `Zeile ${step.line} wird ausgeführt.`;
    if (prev) {
      const changed = Object.keys(step.locals).filter(
        name => prev.locals[name] !== step.locals[name]
      );
      if (changed.length > 0) {
        const parts = changed.map(name => `${name} ist jetzt ${step.locals[name]}`);
        text += ` ${parts.join(', ')}.`;
      }
    }
    return text;
  }

  goTo(index: number): void {
    const steps = this._trace.steps;
    if (steps.length === 0) {
      this._narration.textContent = 'Es wurden keine Schritte aufgezeichnet.';
      this._prevBtn.disabled = true;
      this._nextBtn.disabled = true;
      this._onStep(this.label);
      return;
    }
    this._index = Math.min(Math.max(index, 0), steps.length - 1);
    const step = steps[this._index];
    const prev = this._index > 0 ? steps[this._index - 1] : null;

    // Highlight the current line (light blue).
    this._lineEls.forEach((li, i) => {
      const current = i + 1 === step.line;
      li.classList.toggle('jp-mod-current', current);
      if (current) {
        li.setAttribute('aria-current', 'step');
      } else {
        li.removeAttribute('aria-current');
      }
    });

    // Variable table: new or changed values are highlighted.
    this._varsBody.textContent = '';
    const names = Object.keys(step.locals);
    if (names.length === 0) {
      const row = el('tr');
      const cell = el('td', 'jp-JupyILE-muted', 'noch keine Variablen');
      cell.colSpan = 2;
      row.appendChild(cell);
      this._varsBody.appendChild(row);
    }
    for (const name of names) {
      const value = step.locals[name];
      const changed = prev !== null && prev.locals[name] !== value;
      const row = el('tr', changed ? 'jp-mod-changed' : '');
      row.append(
        el('td', 'jp-JupyILE-varName', name),
        el('td', 'jp-JupyILE-varValue', value)
      );
      if (changed) {
        row.title = name in prev!.locals ? 'Wert hat sich geändert' : 'Neue Variable';
      }
      this._varsBody.appendChild(row);
    }

    this._narration.textContent = StepperView.narrationFor(step, prev);

    const out = this._stdout[this._index];
    this._stdoutEl.textContent = out ? out : '(noch keine Ausgabe)';
    this._stdoutEl.classList.toggle('jp-JupyILE-muted', !out);

    this._prevBtn.disabled = this._index === 0;
    this._nextBtn.disabled = this._index === steps.length - 1;
    this._onStep(this.label);
  }
}
