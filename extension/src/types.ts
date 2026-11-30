/**
 * Types that mirror the "Result JSON (version 1)" in CONTRACT.md.
 *
 * If the contract changes, change it here first: the TypeScript compiler
 * will then point at every place in the UI that needs an update.
 */

/** MIME type of the display_data message published by `jupyile.display_check`. */
export const RESULT_MIME = 'application/vnd.jupyile.result+json';

/** Possible outcomes of one check. */
export type CheckStatus =
  | 'passed'
  | 'failed'
  | 'syntax_error'
  | 'error'
  | 'timeout'
  | 'unknown_exercise';

/** How much help the learner wants (setting UI comes later, we send "normal"). */
export type HelpLevel = 'off' | 'little' | 'normal' | 'lots';

/** Payload sent from the frontend to `jupyile.display_check`. */
export interface ICheckPayload {
  exercise_id: string;
  code: string;
  student_id: string;
  seconds_on_task: number;
  help_level: HelpLevel;
}

/** Payload sent to `jupyile.log_event` (fire-and-forget). */
export interface IEventPayload {
  student_id: string;
  exercise_id: string;
  event: 'hint_unlocked' | 'view_switched' | 'feedback';
  level?: number;
  view?: 'graph' | 'steps';
  /** Only for event "feedback": thumbs up or down, plus optional free text. */
  value?: 'up' | 'down';
  text?: string;
}

export interface IErrorInfo {
  type: string | null;
  message: string | null;
  line: number | null;
}

export interface ITestInfo {
  passed: number;
  failed: number;
  failed_names: string[];
}

export interface IHint {
  level: number;
  title: string;
  text: string;
  /** Only present for level 3 ("Lösung"): the model solution. */
  code?: string | null;
}

export interface IExplanation {
  source: 'ollama' | 'fallback';
  model: string | null;
  text: string;
}

export interface ISkillCounts {
  successes: number;
  failures: number;
}

export interface IStudentModel {
  p_correct: number;
  threshold: number;
  offer_hint: boolean;
  skills: { [skill: string]: ISkillCounts };
}

export interface IFlowchart {
  /** Mermaid source, node ids are L<line>, e.g. "L3". */
  mermaid: string;
  /** Line numbers in the order they were executed. */
  executed_lines: number[];
  /** Edges that were taken at least once, e.g. [["L2","L3"]]. */
  taken_edges: [string, string][];
}

export interface ITraceStep {
  /** 1-based line number in `code_lines`. */
  line: number;
  /** Local variables at this step, values already converted to strings (repr). */
  locals: { [name: string]: string };
  /** Printed output (we accept cumulative or per-step, see StepperView). */
  stdout: string;
  /**
   * Optional plain-German sentence for this step (design page 8), e.g.
   * "Durchlauf 2 von 3: i ist jetzt 2. Gleich wird 1 + 2 gerechnet."
   */
  narration?: string | null;
}

export interface ITrace {
  code_lines: string[];
  truncated: boolean;
  /** e.g. "So läuft deine Schleife" (backend, 29.11). */
  title?: string;
  steps: ITraceStep[];
}

export interface IVisual {
  flowchart: IFlowchart | null;
  trace: ITrace | null;
}

/** The full result of one "Prüfen" click. */
export interface ICheckResult {
  version: number;
  exercise_id: string;
  attempt: number;
  status: CheckStatus;
  summary: string;
  error: IErrorInfo | null;
  tests: ITestInfo | null;
  hints: IHint[];
  explanation: IExplanation | null;
  student_model: IStudentModel | null;
  visual: IVisual | null;
}

/** Called by widgets when something should be logged (hint unlocked, view switched). */
export type LogEventFn = (
  event: Omit<IEventPayload, 'student_id' | 'exercise_id'>
) => void;
