/**
 * Small inline SVG icons (24x24 viewBox, stroke = currentColor so they follow
 * the text colour in light and dark themes). Hard-coded, trusted strings.
 */

const svg = (body: string): string =>
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="16" height="16" ' +
  'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" ' +
  `stroke-linejoin="round">${body}</svg>`;

/** Light bulb ("Hinweise"). */
export const BULB_SVG = svg(
  '<path d="M9 18h6"/><path d="M10 22h4"/>' +
    '<path d="M12 2a7 7 0 0 0-4 12.7c.6.5 1 1.3 1 2.1V17h6v-.2c0-.8.4-1.6 1-2.1A7 7 0 0 0 12 2z"/>'
);

/** Padlock (locked hint). */
export const LOCK_SVG = svg(
  '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>'
);

/** Open padlock (hint can be opened). */
export const UNLOCK_SVG = svg(
  '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.5-2"/>'
);

/** Check mark (passed). */
export const CHECK_SVG = svg('<path d="M20 6 9 17l-5-5"/>');

/** Cross in a circle (error). */
export const ERROR_SVG = svg(
  '<circle cx="12" cy="12" r="9"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>'
);

/** Warning triangle (wrong output). */
export const WARN_SVG = svg(
  '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>' +
    '<path d="M12 9v4"/><path d="M12 17h.01"/>'
);

/** Info circle (neutral messages). */
export const INFO_SVG = svg(
  '<circle cx="12" cy="12" r="9"/><path d="M12 16v-4"/><path d="M12 8h.01"/>'
);

export const PLAY_SVG = svg('<path d="M7 4v16l13-8z"/>');
export const PAUSE_SVG = svg('<path d="M8 5v14"/><path d="M16 5v14"/>');
export const PREV_SVG = svg('<path d="m15 18-6-6 6-6"/>');
export const NEXT_SVG = svg('<path d="m9 18 6-6-6-6"/>');

/** Loading spinner (animated via CSS). */
export const SPINNER_SVG = svg('<path d="M21 12a9 9 0 1 1-6.2-8.6"/>');

/** Filled yellow bulb for the "Hervorgehoben" and "Aktiv" states (design page 2). */
export const BULB_ON_SVG =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="16" height="16" ' +
  'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">' +
  '<path fill="#F5C518" d="M12 2a7 7 0 0 0-4 12.7c.6.5 1 1.3 1 2.1V17h6v-.2c0-.8.4-1.6 1-2.1A7 7 0 0 0 12 2z"/>' +
  '<path fill="none" d="M9 18h6"/><path fill="none" d="M10 22h4"/></svg>';

/** Check mark in a filled green circle ("Richtig"). */
export const CHECK_CIRCLE_SVG =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="22" height="22">' +
  '<circle cx="12" cy="12" r="11" fill="#009E73"/>' +
  '<path d="M7 12.5l3.2 3.2L17 9" fill="none" stroke="#fff" stroke-width="2.6" ' +
  'stroke-linecap="round" stroke-linejoin="round"/></svg>';

export const THUMB_UP_SVG = svg(
  '<path d="M7 10v11"/><path d="M15 5.9 14 10h5.8a2 2 0 0 1 2 2.3l-1.4 7A2 2 0 0 1 18.5 21H7V10l4-8a3 3 0 0 1 3 3.9z"/>' +
    '<path d="M3 10h4v11H3z"/>'
);

export const THUMB_DOWN_SVG = svg(
  '<path d="M17 14V3"/><path d="M9 18.1 10 14H4.2a2 2 0 0 1-2-2.3l1.4-7A2 2 0 0 1 5.5 3H17v11l-4 8a3 3 0 0 1-3-3.9z"/>' +
    '<path d="M21 14h-4V3h4z"/>'
);
