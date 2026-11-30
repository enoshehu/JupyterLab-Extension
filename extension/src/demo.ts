/**
 * Example results for the dev-only command `jupyile:demo-results`.
 *
 * The data lives in extension/fixtures/sample_results.json so the backend team
 * can read the same examples. It is outside src/, so we cannot `import` it
 * (TypeScript only compiles files under src/). Instead we use `require`, which
 * webpack (jupyter-builder) resolves at bundle time relative to lib/demo.js,
 * i.e. ../fixtures/sample_results.json.
 */

import { ICheckResult } from './types';

// Only webpack provides `require`; tell TypeScript it exists.
declare const require: (path: string) => unknown;

export const DEMO_RESULTS: ICheckResult[] = (
  require('../fixtures/sample_results.json') as { results: ICheckResult[] }
).results;
