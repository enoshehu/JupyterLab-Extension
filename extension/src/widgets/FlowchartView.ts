/**
 * "Graph" view: the flowchart of the student's code, rendered with
 * JupyterLab's own Mermaid support (IMermaidManager.renderSvg).
 *
 * After rendering we
 *   - mark every executed node (Mermaid node ids look like "...flowchart-L3-0"
 *     for our node "L3"),
 *   - mark every taken edge (Mermaid edge ids look like "...L_L2_L3_0"),
 *   - offer "Ablauf abspielen" which walks through `executed_lines`
 *     and highlights the current node, with Back / Next buttons.
 */

import { IMermaidManager } from '@jupyterlab/mermaid';

import { button, el } from '../dom';
import { NEXT_SVG, PAUSE_SVG, PLAY_SVG, PREV_SVG } from '../icons';
import { IFlowchart } from '../types';

/** Milliseconds per step while playing. */
const PLAY_INTERVAL_MS = 800;

export class FlowchartView {
  readonly node: HTMLElement;

  private _flow: IFlowchart;
  private _canvas: HTMLElement;
  private _svg: SVGSVGElement | null = null;
  private _index = -1; // -1 = not playing / no current node
  private _timer: number | undefined;

  private _playBtn: HTMLButtonElement;
  private _prevBtn: HTMLButtonElement;
  private _nextBtn: HTMLButtonElement;
  private _label: HTMLElement;

  constructor(flow: IFlowchart, mermaid: IMermaidManager | null) {
    this._flow = flow;
    this.node = el('div', 'jp-JupyILE-flow');

    // Controls row: play/pause, back, next, "Schritt x von y".
    const controls = el('div', 'jp-JupyILE-controls');
    this._playBtn = button('jp-JupyILE-playBtn', 'Ablauf abspielen', {
      iconSvg: PLAY_SVG
    });
    this._prevBtn = button('jp-JupyILE-iconBtn', '', {
      iconSvg: PREV_SVG,
      ariaLabel: 'Vorheriger Schritt'
    });
    this._nextBtn = button('jp-JupyILE-iconBtn', '', {
      iconSvg: NEXT_SVG,
      ariaLabel: 'Nächster Schritt'
    });
    this._label = el('span', 'jp-JupyILE-stepLabel');
    this._label.setAttribute('aria-live', 'polite');
    controls.append(this._playBtn, this._prevBtn, this._nextBtn, this._label);

    this._playBtn.addEventListener('click', () => this._togglePlay());
    this._prevBtn.addEventListener('click', () => this._step(-1));
    this._nextBtn.addEventListener('click', () => this._step(+1));

    this._canvas = el('div', 'jp-JupyILE-flowCanvas', 'Ablaufdiagramm wird gezeichnet …');
    this._canvas.setAttribute('role', 'img');
    this._canvas.setAttribute(
      'aria-label',
      'Ablaufdiagramm deines Codes. Ausgeführte Schritte sind blau markiert.'
    );

    this.node.append(this._canvas, controls);
    this._updateControls();
    void this._render(mermaid);
  }

  /** Stop playing (e.g. when the card is hidden). */
  stop(): void {
    this._stopPlay();
  }

  /** Stop the timer when the view is removed. */
  dispose(): void {
    this._stopPlay();
  }

  private async _render(mermaid: IMermaidManager | null): Promise<void> {
    if (!mermaid) {
      this._showSource('Mermaid ist in diesem JupyterLab nicht verfügbar.');
      return;
    }
    try {
      const info = await mermaid.renderSvg(this._flow.mermaid);
      // renderSvg returns an SVG string. Parse it as XML (no scripts run) and
      // import the <svg> element so we can style individual nodes.
      const doc = new DOMParser().parseFromString(info.svg, 'image/svg+xml');
      const svg = doc.querySelector('svg');
      if (!svg) {
        throw new Error('no <svg> in mermaid output');
      }
      this._svg = document.importNode(svg, true) as unknown as SVGSVGElement;
      this._svg.removeAttribute('height');
      this._svg.style.maxWidth = info.width ? `${info.width}px` : '100%';
      this._svg.style.width = '100%';
      this._canvas.textContent = '';
      this._canvas.appendChild(this._svg);
      this._markExecuted();
    } catch (err) {
      console.warn('jupyile: mermaid rendering failed', err);
      this._showSource('Das Diagramm konnte nicht gezeichnet werden.');
    }
  }

  /** Fallback: show the Mermaid text so nothing is lost. */
  private _showSource(message: string): void {
    this._canvas.textContent = '';
    this._canvas.appendChild(el('p', 'jp-JupyILE-muted', message));
    const pre = el('pre', 'jp-JupyILE-code');
    pre.appendChild(el('code', undefined, this._flow.mermaid));
    this._canvas.appendChild(pre);
  }

  /** All SVG groups that belong to our node "L<line>". */
  private _nodesFor(line: number): Element[] {
    if (!this._svg) {
      return [];
    }
    // The trailing "-" makes sure L3 does not also match L30.
    return Array.from(
      this._svg.querySelectorAll(`g.node[id*="flowchart-L${line}-"]`)
    );
  }

  /** SVG paths of the edge from -> to (Mermaid v11: "L_<from>_<to>_<n>"). */
  private _edgesFor(from: string, to: string): Element[] {
    if (!this._svg) {
      return [];
    }
    const v11 = `L_${from}_${to}_`;
    const v10 = `L-${from}-${to}-`; // older Mermaid naming, just in case
    return Array.from(
      this._svg.querySelectorAll(
        `path[id*="${v11}"], path[data-id*="${v11}"], path[id*="${v10}"]`
      )
    );
  }

  private _markExecuted(): void {
    for (const line of new Set(this._flow.executed_lines)) {
      this._nodesFor(line).forEach(n => n.classList.add('jp-JupyILE-executed'));
    }
    for (const [from, to] of this._flow.taken_edges ?? []) {
      this._edgesFor(from, to).forEach(e => e.classList.add('jp-JupyILE-taken'));
    }
  }

  // ----- stepping through the execution -------------------------------------

  private get _count(): number {
    return this._flow.executed_lines.length;
  }

  private _step(delta: number): void {
    this._stopPlay();
    this._goTo(Math.min(Math.max(this._index + delta, 0), this._count - 1));
  }

  private _goTo(index: number): void {
    this._index = index;
    if (this._svg) {
      this._svg
        .querySelectorAll('.jp-JupyILE-current')
        .forEach(n => n.classList.remove('jp-JupyILE-current'));
      const line = this._flow.executed_lines[index];
      if (line !== undefined) {
        this._nodesFor(line).forEach(n => n.classList.add('jp-JupyILE-current'));
      }
    }
    this._updateControls();
  }

  private _togglePlay(): void {
    if (this._timer !== undefined) {
      this._stopPlay();
      return;
    }
    // Restart from the beginning when we are at the end.
    if (this._index < 0 || this._index >= this._count - 1) {
      this._goTo(0);
    }
    this._timer = window.setInterval(() => {
      if (this._index >= this._count - 1) {
        this._stopPlay();
      } else {
        this._goTo(this._index + 1);
      }
    }, PLAY_INTERVAL_MS);
    this._updateControls();
  }

  private _stopPlay(): void {
    if (this._timer !== undefined) {
      window.clearInterval(this._timer);
      this._timer = undefined;
    }
    this._updateControls();
  }

  private _updateControls(): void {
    const playing = this._timer !== undefined;
    const label = this._playBtn.querySelector('.jp-JupyILE-btnLabel');
    if (label) {
      label.textContent = playing ? 'Pause' : 'Ablauf abspielen';
    }
    const iconHost = this._playBtn.querySelector('.jp-JupyILE-icon');
    if (iconHost) {
      iconHost.innerHTML = playing ? PAUSE_SVG : PLAY_SVG;
    }
    this._playBtn.setAttribute('aria-pressed', String(playing));
    this._playBtn.disabled = this._count === 0;
    this._prevBtn.disabled = this._index <= 0;
    this._nextBtn.disabled = this._index >= this._count - 1;

    if (this._index < 0) {
      this._label.textContent = `${this._count} Schritte ausgeführt`;
    } else {
      const line = this._flow.executed_lines[this._index];
      this._label.textContent = `Schritt ${this._index + 1} von ${this._count} · Zeile ${line}`;
    }
  }
}
