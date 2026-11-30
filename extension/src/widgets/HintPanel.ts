/**
 * The "PyTest Tutor" panel (design pages 3-5): very light blue background,
 * Hint-Blau border, hints as cards SIDE BY SIDE:
 *
 *   | Hinweis 1 von 3 | [Hinweis 2 anzeigen] | [🔒 Hinweis 3 anzeigen] |
 *
 * Hidden until the student clicks the "Hinweise" button; then hint 1 opens.
 * Each slot is either an opened card or a button. A hint can only be opened
 * after the one before it (hint 3 = "Lösung" with the solution code).
 * Every unlock is logged with `log_event` (event "hint_unlocked").
 */

import { button, el } from '../dom';
import { LOCK_SVG } from '../icons';
import { ICheckResult, IHint, LogEventFn } from '../types';

let panelCounter = 0;

export class HintPanel {
  readonly node: HTMLElement;
  readonly id: string;

  private _hints: IHint[];
  private _slots: HTMLElement[] = [];
  private _opened = new Set<number>();
  private _footer: HTMLElement;
  private _summary: string;
  private _log: LogEventFn;

  constructor(result: ICheckResult, log: LogEventFn) {
    this._log = log;
    this._summary = result.summary;
    // Sort by level so the order is always 1, 2, 3.
    this._hints = [...result.hints].sort((a, b) => a.level - b.level);
    this.id = `jp-JupyILE-hints-${++panelCounter}`;

    this.node = el('section', 'jp-JupyILE-card jp-JupyILE-tutor');
    this.node.id = this.id;
    this.node.setAttribute('aria-label', 'PyTest Tutor – Hinweise');
    this.node.hidden = true;

    const header = el('header', 'jp-JupyILE-cardHeader');
    header.appendChild(el('h3', 'jp-JupyILE-cardTitle', 'PyTest Tutor'));
    this.node.appendChild(header);

    const grid = el('div', 'jp-JupyILE-hintGrid');
    grid.style.setProperty('--jupyile-cols', String(this._hints.length));
    grid.setAttribute('aria-live', 'polite');
    for (let i = 0; i < this._hints.length; i++) {
      const slot = el('div', 'jp-JupyILE-hintSlot');
      this._slots.push(slot);
      grid.appendChild(slot);
    }
    this.node.appendChild(grid);

    this._footer = el('footer', 'jp-JupyILE-tutorFooter');
    this.node.appendChild(this._footer);
    this._render();
  }

  get isOpen(): boolean {
    return !this.node.hidden;
  }

  /** Show/hide the panel. The first time it opens, hint 1 is unlocked. */
  toggle(): boolean {
    this.node.hidden = !this.node.hidden;
    if (!this.node.hidden && this._hints.length > 0 && this._opened.size === 0) {
      this._open(0);
    }
    return !this.node.hidden;
  }

  /** A hint can be opened when the one before it is open. */
  private _canOpen(index: number): boolean {
    return index === 0 || this._opened.has(index - 1);
  }

  private _open(index: number): void {
    if (this._opened.has(index) || !this._canOpen(index)) {
      return;
    }
    this._opened.add(index);
    this._log({ event: 'hint_unlocked', level: this._hints[index].level });
    this._render();
    // Keep keyboard focus useful: move it to the next hint button, if any.
    const next = this._slots[index + 1]?.querySelector('button');
    if (index > 0 && next && !next.disabled) {
      next.focus();
    }
  }

  /** Re-draw every slot (cheap: at most 3) and the footer. */
  private _render(): void {
    this._hints.forEach((hint, index) => {
      const slot = this._slots[index];
      slot.textContent = '';
      if (this._opened.has(index)) {
        slot.appendChild(this._renderHint(hint));
        return;
      }
      const locked = !this._canOpen(index);
      const btn = button(
        'jp-JupyILE-unlockBtn' + (locked ? ' jp-mod-locked' : ''),
        `Hinweis ${hint.level} anzeigen`,
        { iconSvg: locked ? LOCK_SVG : undefined }
      );
      btn.disabled = locked;
      btn.setAttribute(
        'aria-label',
        locked
          ? `Hinweis ${hint.level} anzeigen (gesperrt – öffne zuerst Hinweis ${hint.level - 1})`
          : `Hinweis ${hint.level} anzeigen`
      );
      if (locked) {
        btn.title = `Öffne zuerst Hinweis ${hint.level - 1}`;
      }
      btn.addEventListener('click', () => this._open(index));
      slot.appendChild(btn);
    });

    const allOpen = this._opened.size === this._hints.length;
    this._footer.textContent = allOpen
      ? 'Das waren alle Hinweise. Du schaffst das!'
      : this._summary;
    this._footer.hidden = !this._footer.textContent;
  }

  private _renderHint(hint: IHint): HTMLElement {
    const isSolution = hint.code !== undefined && hint.code !== null;
    const card = el(
      'article',
      'jp-JupyILE-hint' + (isSolution ? ' jp-JupyILE-hint-solution' : '')
    );
    card.appendChild(el('h4', 'jp-JupyILE-hintTitle', hint.title));
    if (hint.text) {
      card.appendChild(el('p', 'jp-JupyILE-hintText', hint.text));
    }
    if (isSolution) {
      const pre = el('pre', 'jp-JupyILE-code');
      pre.appendChild(el('code', undefined, hint.code as string));
      pre.setAttribute('aria-label', 'Musterlösung');
      card.appendChild(pre);
    }
    return card;
  }
}
