/**
 * "War das hilfreich?" (design page 9, optional building block).
 *
 *   War das hilfreich?  [👍 Hilfreich]  [👎 Nicht hilfreich]
 *
 * - Thumbs up   -> selected (thick border) + "Danke für dein Feedback!"
 * - Thumbs down -> selected + text field "Was hat gefehlt? (optional)" + "Senden"
 * Logged with log_event: { event: "feedback", value: "up" | "down" } on click,
 * and a second { event: "feedback", value: "down", text } when text is sent.
 */

import { button, el } from '../dom';
import { THUMB_DOWN_SVG, THUMB_UP_SVG } from '../icons';
import { LogEventFn } from '../types';

export class FeedbackBar {
  readonly node: HTMLElement;

  constructor(log: LogEventFn) {
    this.node = el('div', 'jp-JupyILE-feedback');
    this.node.setAttribute('role', 'group');
    this.node.setAttribute('aria-label', 'Feedback zu dieser Hilfe');

    const row = el('div', 'jp-JupyILE-feedbackRow');
    row.appendChild(el('span', 'jp-JupyILE-feedbackQ', 'War das hilfreich?'));
    const up = button('jp-JupyILE-thumbBtn', 'Hilfreich', { iconSvg: THUMB_UP_SVG });
    const down = button('jp-JupyILE-thumbBtn', 'Nicht hilfreich', {
      iconSvg: THUMB_DOWN_SVG
    });
    up.setAttribute('aria-pressed', 'false');
    down.setAttribute('aria-pressed', 'false');
    const thanks = el('span', 'jp-JupyILE-feedbackThanks', 'Danke für dein Feedback!');
    thanks.setAttribute('role', 'status');
    thanks.hidden = true;
    row.append(up, down, thanks);
    this.node.appendChild(row);

    // Free text form, only after thumbs down.
    const form = el('form', 'jp-JupyILE-feedbackForm');
    form.hidden = true;
    const input = el('input', 'jp-JupyILE-feedbackInput');
    input.type = 'text';
    input.placeholder = 'Was hat gefehlt? (optional)';
    input.setAttribute('aria-label', 'Was hat gefehlt? (optional)');
    input.maxLength = 500;
    const send = button('jp-JupyILE-sendBtn', 'Senden');
    send.type = 'submit';
    form.append(input, send);
    this.node.appendChild(form);

    up.addEventListener('click', () => {
      if (up.getAttribute('aria-pressed') === 'true') {
        return;
      }
      up.setAttribute('aria-pressed', 'true');
      down.setAttribute('aria-pressed', 'false');
      down.hidden = true; // page 9: only the chosen button stays
      form.hidden = true;
      thanks.hidden = false;
      log({ event: 'feedback', value: 'up' });
    });

    down.addEventListener('click', () => {
      if (down.getAttribute('aria-pressed') === 'true') {
        return; // already chosen, do not log twice
      }
      down.setAttribute('aria-pressed', 'true');
      up.setAttribute('aria-pressed', 'false');
      form.hidden = false;
      input.focus();
      log({ event: 'feedback', value: 'down' });
    });

    form.addEventListener('submit', e => {
      e.preventDefault();
      // Second event only if there is text (the "down" itself is already logged).
      const text = input.value.trim();
      if (text) {
        log({ event: 'feedback', value: 'down', text });
      }
      form.hidden = true;
      up.hidden = true;
      thanks.hidden = false;
    });
  }
}
