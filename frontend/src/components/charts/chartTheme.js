// Chart tokens for the dark app surface (#0b1020-ish cards). The series colour was checked with the
// dataviz palette validator on that surface: lightness band and 3:1 contrast both pass.
export const SERIES = '#10b981';
export const GRID = 'rgba(255,255,255,0.08)';
export const BASELINE = 'rgba(255,255,255,0.22)';
export const INK_SECONDARY = '#94a3b8'; // slate-400: axis ticks, reference lines
export const INK_PRIMARY = '#e2e8f0'; // slate-200: direct labels

/** A rounded "nice" axis maximum and ticks, e.g. 5750 -> {max: 6000, ticks: [0, 2000, 4000, 6000]}. */
export function niceScale(value, count = 3) {
  if (!(value > 0)) return { max: 1000, ticks: [0, 500, 1000] };
  const rough = value / count;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * power).find((s) => s >= rough);
  const max = Math.ceil(value / step) * step;
  const ticks = [];
  for (let tick = 0; tick <= max + step / 2; tick += step) ticks.push(tick);
  return { max, ticks };
}
