/**
 * Talking to the notebook kernel.
 *
 * We do NOT run the student's cell. Instead we send a tiny, separate piece of
 * Python code to the same kernel:
 *
 *   import jupyile as __jupyile; __jupyile.display_check("<BASE64>")
 *
 * The kernel answers with one `display_data` message that carries our result
 * JSON under the MIME type `application/vnd.jupyile.result+json`.
 * Because we call the kernel directly (not through the cell's output area),
 * nothing is written into the saved notebook.
 */

import { Kernel, KernelMessage } from '@jupyterlab/services';

import { ICheckPayload, ICheckResult, IEventPayload, RESULT_MIME } from './types';

/** How long we wait for a check before giving up (pytest can be slow). */
export const CHECK_TIMEOUT_MS = 60_000;

/** Friendly German message when the Python package is missing in the kernel. */
export const MSG_NOT_INSTALLED =
  'Das Python-Paket „jupyile“ ist in diesem Kernel nicht installiert. ' +
  'Bitte im Projektordner im Terminal ausführen: pip install -e backend ' +
  '— und danach den Kernel neu starten (Kernel → Kernel neu starten).';

export const MSG_NO_KERNEL =
  'Es ist kein Python-Kernel verbunden. Bitte oben rechts einen Kernel ' +
  'auswählen oder starten und dann nochmal „Prüfen“ klicken.';

export const MSG_TIMEOUT =
  'Die Prüfung hat zu lange gedauert. Läuft vielleicht noch eine andere ' +
  'Zelle oder eine Endlosschleife? Unterbrich den Kernel (■) und versuch es nochmal.';

/**
 * Encode any JSON value as base64 of its UTF-8 bytes.
 *
 * `btoa` alone only works for Latin-1 characters, so "ü" or "→" would break.
 * We first turn the string into UTF-8 bytes with TextEncoder, then base64 them.
 */
export function toBase64Json(value: unknown): string {
  const bytes = new TextEncoder().encode(JSON.stringify(value));
  let binary = '';
  // Process in chunks so very long code does not overflow the call stack.
  const chunkSize = 0x8000;
  for (let i = 0; i < bytes.length; i += chunkSize) {
    const chunk = bytes.subarray(i, i + chunkSize);
    binary += String.fromCharCode.apply(null, Array.from(chunk));
  }
  return btoa(binary);
}

/** Result of `runCheck`: either the parsed result or a German error message. */
export type CheckOutcome =
  | { ok: true; result: ICheckResult }
  | { ok: false; message: string };

/** Pull our result out of a display_data / execute_result message, if present. */
function extractResult(msg: KernelMessage.IIOPubMessage): ICheckResult | null {
  const type = msg.header.msg_type;
  if (type !== 'display_data' && type !== 'execute_result') {
    return null;
  }
  const content = msg.content as KernelMessage.IDisplayDataMsg['content'];
  const raw = content.data?.[RESULT_MIME];
  if (raw === undefined || raw === null) {
    return null;
  }
  // JSON MIME types normally arrive as objects, but accept a JSON string too.
  if (typeof raw === 'string') {
    try {
      return JSON.parse(raw) as ICheckResult;
    } catch {
      return null;
    }
  }
  return raw as unknown as ICheckResult;
}

/** True when the kernel error means "import jupyile failed". */
function isNotInstalledError(ename: string, evalue: string): boolean {
  return (
    (ename === 'ModuleNotFoundError' || ename === 'ImportError') &&
    evalue.includes('jupyile')
  );
}

/**
 * Run `jupyile.display_check(...)` in the given kernel and wait for the result.
 * Never throws: all problems come back as `{ ok: false, message }`.
 */
export async function runCheck(
  kernel: Kernel.IKernelConnection | null | undefined,
  payload: ICheckPayload,
  timeoutMs: number = CHECK_TIMEOUT_MS
): Promise<CheckOutcome> {
  if (!kernel || kernel.isDisposed || kernel.status === 'dead') {
    return { ok: false, message: MSG_NO_KERNEL };
  }

  const code =
    'import jupyile as __jupyile; ' +
    `__jupyile.display_check("${toBase64Json(payload)}")`;

  let result: ICheckResult | null = null;
  let kernelError: { ename: string; evalue: string } | null = null;

  let future: Kernel.IShellFuture<
    KernelMessage.IExecuteRequestMsg,
    KernelMessage.IExecuteReplyMsg
  >;
  try {
    future = kernel.requestExecute({
      code,
      silent: false,
      store_history: false
    });
  } catch (err) {
    return { ok: false, message: MSG_NO_KERNEL };
  }

  // Collect IOPub messages that belong to our request.
  future.onIOPub = msg => {
    const found = extractResult(msg);
    if (found) {
      result = found;
    } else if (msg.header.msg_type === 'error') {
      const c = msg.content as KernelMessage.IErrorMsg['content'];
      kernelError = { ename: c.ename, evalue: c.evalue };
    }
  };

  let timer: number | undefined;
  const timeout = new Promise<'timeout'>(resolve => {
    timer = window.setTimeout(() => resolve('timeout'), timeoutMs);
  });

  try {
    const winner = await Promise.race([future.done, timeout]);
    if (winner === 'timeout') {
      future.dispose();
      return { ok: false, message: MSG_TIMEOUT };
    }
    const reply = winner as KernelMessage.IExecuteReplyMsg;
    if (reply.content.status === 'error' && !kernelError) {
      kernelError = { ename: reply.content.ename, evalue: reply.content.evalue };
    }
  } catch (err) {
    // future.done rejects when the kernel restarts or the request is aborted.
    return {
      ok: false,
      message:
        'Die Verbindung zum Kernel wurde unterbrochen (Neustart?). ' +
        'Bitte nochmal „Prüfen“ klicken.'
    };
  } finally {
    window.clearTimeout(timer);
  }

  if (result) {
    return { ok: true, result };
  }
  // TypeScript cannot see that the callback above may have assigned it.
  const kErr = kernelError as { ename: string; evalue: string } | null;
  if (kErr) {
    if (isNotInstalledError(kErr.ename, kErr.evalue)) {
      return { ok: false, message: MSG_NOT_INSTALLED };
    }
    return {
      ok: false,
      message:
        `Beim Prüfen ist im Kernel ein Fehler aufgetreten (${kErr.ename}: ${kErr.evalue}). ` +
        'Ist das Paket „jupyile“ aktuell? (pip install -e backend)'
    };
  }
  return {
    ok: false,
    message:
      'Der Kernel hat kein Prüf-Ergebnis geschickt. Ist das Paket „jupyile“ ' +
      'aktuell installiert? (pip install -e backend, dann Kernel neu starten)'
  };
}

/**
 * Log an event (hint unlocked, view switched). Fire-and-forget:
 * `silent: true` means no output and no execution counter change.
 */
export function logEvent(
  kernel: Kernel.IKernelConnection | null | undefined,
  event: IEventPayload
): void {
  if (!kernel || kernel.isDisposed || kernel.status === 'dead') {
    return;
  }
  try {
    const future = kernel.requestExecute({
      code:
        'import jupyile as __jupyile; ' +
        `__jupyile.log_event("${toBase64Json(event)}")`,
      silent: true,
      store_history: false
    });
    // We do not care about the answer, but avoid unhandled rejections.
    future.done.catch(() => undefined);
  } catch (err) {
    console.debug('jupyile: could not log event', err);
  }
}
