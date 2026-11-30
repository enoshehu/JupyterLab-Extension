/**
 * The coloured status box at the top of the result (Sinem's mockup, pages 2-7):
 *
 *  - passed                         -> green "Richtig" bar (#009E73, green
 *                                      accent on the left); if a visualization
 *                                      exists, a "▶ Ablauf ansehen" button on the right
 *  - failed with explanation        -> amber box (#BA7517) with the explanation
 *  - failed / syntax_error / error  -> light red box, red text:
 *                                         TypeError
 *                                         Traceback (most recent call last)
 *                                         ----> 3 c = a + b
 *                                         TypeError: unsupported operand ...
 *  - timeout / unknown_exercise     -> neutral box
 *
 * Hint button "3 Hinweise" (page 2) has three states:
 *   Normal         thin grey border, outline bulb
 *   Hervorgehoben  yellow glow + yellow bulb (student_model.offer_hint is true)
 *   Aktiv          thick dark border (the PyTest Tutor panel is open)
 */

import { button, el, icon } from '../dom';
import {
  BULB_ON_SVG,
  BULB_SVG,
  CHECK_CIRCLE_SVG,
  INFO_SVG,
  PLAY_SVG,
  WARN_SVG
} from '../icons';
import { ICheckResult } from '../types';

type Tone = 'passed' | 'warn' | 'error' | 'neutral';

/** Decide the colour of the box from the result. */
export function toneOf(result: ICheckResult): Tone {
  switch (result.status) {
    case 'passed':
      return 'passed';
    case 'failed':
      return result.explanation ? 'warn' : 'error';
    case 'syntax_error':
    case 'error':
      return 'error';
    default:
      return 'neutral';
  }
}

/** Short German headline for the non-error states. */
function headline(result: ICheckResult): string {
  switch (result.status) {
    case 'passed':
      return 'Richtig';
    case 'failed':
      return result.explanation
        ? 'Dein Code läuft, aber das Ergebnis stimmt noch nicht.'
        : 'Noch nicht ganz – ein Test ist noch rot.';
    case 'timeout':
      return 'Dein Code hat zu lange gebraucht.';
    case 'unknown_exercise':
      return 'Diese Aufgabe kenne ich (noch) nicht.';
    default:
      return 'Ergebnis';
  }
}

export interface IStatusBoxOptions {
  /** The student's code, used for the "----> 3 c = a + b" line. */
  codeLines: string[];
  onHintClick: () => void;
  /** Present only when there is something to visualize. */
  onShowVisual?: () => void;
}

export class StatusBox {
  readonly node: HTMLElement;
  private _hintButton: HTMLButtonElement | null = null;
  private _visualButton: HTMLButtonElement | null = null;

  constructor(result: ICheckResult, options: IStatusBoxOptions) {
    const tone = toneOf(result);
    this.node = el('div', `jp-JupyILE-status jp-JupyILE-status-${tone}`);
    this.node.setAttribute('role', 'status');

    if (tone === 'passed') {
      const i = icon(CHECK_CIRCLE_SVG);
      i.classList.add('jp-JupyILE-statusIcon', 'jp-JupyILE-checkCircle');
      this.node.appendChild(i);
    } else if (tone === 'warn' || tone === 'neutral') {
      const i = icon(tone === 'warn' ? WARN_SVG : INFO_SVG);
      i.classList.add('jp-JupyILE-statusIcon');
      this.node.appendChild(i);
    }

    const body = el('div', 'jp-JupyILE-statusBody');
    if (tone === 'error') {
      this._renderErrorBody(body, result, options.codeLines);
    } else {
      body.appendChild(el('div', 'jp-JupyILE-statusTitle', headline(result)));
    }

    if (tone === 'warn' && result.explanation) {
      body.appendChild(
        el('p', 'jp-JupyILE-explanation', result.explanation.text)
      );
      const label =
        result.explanation.source === 'ollama'
          ? 'Erklärung (lokales KI-Modell)'
          : 'Erklärung (automatisch)';
      body.appendChild(el('span', 'jp-JupyILE-sourceLabel', label));
    }

    // Failed tests without an exception: say how many are green.
    if (result.status === 'failed' && result.tests) {
      const total = result.tests.passed + result.tests.failed;
      if (total > 0) {
        body.appendChild(
          el(
            'div',
            'jp-JupyILE-testCount',
            `${result.tests.passed} von ${total} Tests bestanden`
          )
        );
      }
    }

    // No hints (e.g. timeout, unknown exercise): show the summary here.
    if (
      result.status !== 'passed' &&
      result.hints.length === 0 &&
      result.summary
    ) {
      body.appendChild(el('p', 'jp-JupyILE-summary', result.summary));
    }
    this.node.appendChild(body);

    // Right side: "Ablauf ansehen" (passed) or the hint bulb button.
    if (options.onShowVisual) {
      const btn = button('jp-JupyILE-visualBtn', 'Ablauf ansehen', {
        iconSvg: PLAY_SVG
      });
      btn.setAttribute('aria-expanded', 'false');
      btn.addEventListener('click', () => options.onShowVisual!());
      this._visualButton = btn;
      this.node.appendChild(btn);
    }

    if (result.hints.length > 0) {
      const count = result.hints.length;
      const offer = !!result.student_model?.offer_hint;
      const btn = button('jp-JupyILE-hintBtn', `${count} Hinweise`, {
        iconSvg: offer ? BULB_ON_SVG : BULB_SVG,
        ariaLabel: offer
          ? `${count} Hinweise anzeigen – brauchst du Hilfe?`
          : `${count} Hinweise anzeigen`,
        title: offer ? 'Brauchst du Hilfe?' : undefined
      });
      btn.setAttribute('aria-expanded', 'false');
      if (offer) {
        btn.classList.add('jp-mod-offer'); // "Hervorgehoben"
      }
      btn.addEventListener('click', () => options.onHintClick());
      this._hintButton = btn;
      this.node.appendChild(btn);
    }
  }

  /** Red error block: type, "Traceback", arrow line with the code, message. */
  private _renderErrorBody(
    body: HTMLElement,
    result: ICheckResult,
    codeLines: string[]
  ): void {
    const err = result.error;
    const type =
      err?.type ?? (result.status === 'syntax_error' ? 'SyntaxError' : null);

    if (!type) {
      // Failed tests without exception and without explanation.
      body.appendChild(el('div', 'jp-JupyILE-statusTitle', headline(result)));
      return;
    }
    body.appendChild(el('div', 'jp-JupyILE-errorType', type));
    const pre = el('pre', 'jp-JupyILE-traceback');
    if (result.status !== 'syntax_error') {
      pre.appendChild(
        el('span', 'jp-JupyILE-tbHead', 'Traceback (most recent call last)\n')
      );
    }
    if (err?.line) {
      const source = (codeLines[err.line - 1] ?? '').trim();
      pre.appendChild(el('span', 'jp-JupyILE-tbArrow', '----> '));
      pre.appendChild(
        el('span', 'jp-JupyILE-tbCode', `${err.line} ${source}\n`)
      );
    }
    pre.appendChild(
      el(
        'span',
        'jp-JupyILE-tbMessage',
        err?.message ? `${type}: ${err.message}` : type
      )
    );
    body.appendChild(pre);
  }

  /** Called when the hint panel opens/closes: switch to/from "Aktiv". */
  setHintsOpen(open: boolean): void {
    if (!this._hintButton) {
      return;
    }
    this._hintButton.setAttribute('aria-expanded', String(open));
    this._hintButton.classList.toggle('jp-mod-active', open);
    if (open) {
      // Once opened, the glow has done its job.
      this._hintButton.classList.remove('jp-mod-offer');
      this._hintButton.querySelector('.jp-JupyILE-icon')!.innerHTML =
        BULB_ON_SVG;
    }
  }

  /** Called when the visualization opens/closes. */
  setVisualOpen(open: boolean): void {
    this._visualButton?.setAttribute('aria-expanded', String(open));
    this._visualButton?.classList.toggle('jp-mod-active', open);
  }

  /** aria-controls for the panels the buttons open. */
  setControls(hintsId: string | null, visualId: string | null): void {
    if (hintsId) {
      this._hintButton?.setAttribute('aria-controls', hintsId);
    }
    if (visualId) {
      this._visualButton?.setAttribute('aria-controls', visualId);
    }
  }
}
