/**
 * Tiny DOM helpers so the widgets stay short and readable.
 * We use plain DOM (no React) to keep the extension easy to follow.
 */

/** Create an element with a class name and optional text. */
export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  className?: string,
  text?: string
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (className) {
    node.className = className;
  }
  if (text !== undefined) {
    // textContent (never innerHTML) so student code / kernel text cannot inject HTML.
    node.textContent = text;
  }
  return node;
}

/** Create a <button type="button"> with a label, optional icon and aria-label. */
export function button(
  className: string,
  label: string,
  options: { iconSvg?: string; ariaLabel?: string; title?: string } = {}
): HTMLButtonElement {
  const btn = el('button', `jp-JupyILE-btn ${className}`);
  btn.type = 'button';
  if (options.iconSvg) {
    btn.appendChild(icon(options.iconSvg));
  }
  if (label) {
    btn.appendChild(el('span', 'jp-JupyILE-btnLabel', label));
  }
  if (options.ariaLabel) {
    btn.setAttribute('aria-label', options.ariaLabel);
  }
  if (options.title) {
    btn.title = options.title;
  }
  return btn;
}

/**
 * Turn one of our trusted, hard-coded SVG strings (see icons.ts) into an element.
 * Never pass text that came from the kernel here.
 */
export function icon(svg: string): HTMLSpanElement {
  const span = el('span', 'jp-JupyILE-icon');
  span.setAttribute('aria-hidden', 'true');
  span.innerHTML = svg;
  return span;
}
