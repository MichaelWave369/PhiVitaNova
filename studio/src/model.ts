export const stations = [
  ['r01', 'Cellular Regeneration'], ['r02', 'Bioelectric Morphogenesis'],
  ['r03', 'Physiological Sensing'], ['r04', 'Neural Interface'],
  ['r05', 'Assistive Cybernetics'], ['r06', 'Photobiology'],
  ['r07', 'Adaptive Feedback'], ['r08', 'Synthetic Digital Twin'],
  ['integrity', 'Scientific Integrity'],
] as const;

export type Station = typeof stations[number][0];
export type RunConfig = {station: Station; seed: number; steps: number; scale: number};
export type Data = Record<string, unknown>;
export type Series = Record<string, number[]>;
export type RunResult = Data & {
  station: Station;
  classification: string;
  series: Series;
  metrics: Data;
  limitations: string | string[];
  receipt: unknown;
  guardian: unknown;
};

export function object(value: unknown): value is Data {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function decimal(text: string) {
  if (text.length > 32 || !/^[0-9]+(?:\.[0-9]+)?$/.test(text)) return NaN;
  return Number(text);
}

export function config(station: string, seed: string, steps: string, scale: string): RunConfig {
  const selected = stations.find(([id]) => id === station);
  const s = decimal(seed), n = decimal(steps), k = decimal(scale);
  if (!selected) throw new Error('Select a research station.');
  if (!Number.isInteger(s) || s < 0 || s > 2 ** 32 - 1) throw new Error('Seed must be an integer from 0 to 4294967295.');
  if (!Number.isInteger(n) || n < 8 || n > 256) throw new Error('Steps must be an integer from 8 to 256.');
  if (!Number.isFinite(k) || k < 0.25 || k > 2) throw new Error('Scale must be a number between 0.25 and 2.');
  return {station: selected[0], seed:s, steps:n, scale:k};
}

export function parseResult(value: unknown, expected: Station): RunResult {
  if (!object(value) || value.station !== expected || typeof value.classification !== 'string' ||
      !value.classification.trim() ||
      !object(value.metrics) || !object(value.series) || !('receipt' in value) || !('guardian' in value) ||
      !(typeof value.limitations === 'string' ||
        Array.isArray(value.limitations) && value.limitations.every(x => typeof x === 'string'))) {
    throw new Error('The local runner returned an incompatible result.');
  }
  const channels = Object.entries(value.series);
  let length: number | undefined;
  if (channels.length > 64) throw new Error('Too many result channels.');
  for (const [name, points] of channels) {
    if (!name || !Array.isArray(points) || points.length === 0 || points.length > 257 ||
        (length !== undefined && length !== points.length) ||
        !points.every(x => typeof x === 'number' && Number.isFinite(x))) {
      throw new Error('The local runner returned malformed chart data.');
    }
    length = points.length;
  }
  return value as RunResult;
}

export function rows(value: unknown, key: string): Data[] {
  const entries = Array.isArray(value) ? value : object(value) ? value[key] : null;
  if (!Array.isArray(entries)) throw new Error('Local ' + key + ' response is incompatible.');
  return entries.filter(object).slice(0, 100);
}

export function plot(lines: number[][]): string[] {
  const maxAbs = Math.max(1, ...lines.flat().map(Math.abs));
  const flat = lines.flat().map(x => x / maxAbs);
  const lo = Math.min(...flat), hi = Math.max(...flat), span = hi - lo;
  return lines.map(line => line.map((x, i) => {
    const h = span ? (x / maxAbs - lo) / span : 0.5;
    return (24 + 752 * i / Math.max(1, line.length - 1)).toFixed(2) + ',' + (166 - 150 * h).toFixed(2);
  }).join(' '));
}
