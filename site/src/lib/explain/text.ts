// Small helpers for the charts in components/explain/. Each chart is drawn by a plain function that returns markup, at
// build time and again in the browser when the reader changes something, so both always look the same.

const ESCAPES: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" };
export const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ESCAPES[c]);
/** A sentence as markup, escaped, with **bold** parts. */
export const rich = (s: string) => esc(s).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");

/** Whole numbers that add up to `total`, in proportion to the values (largest remainder). */
export function wholeParts(values: readonly number[], total = 100): number[] {
  const sum = values.reduce((a, b) => a + b, 0);
  if (sum <= 0) return values.map(() => 0);
  const exact = values.map((v) => (v / sum) * total);
  const out = exact.map(Math.floor);
  const order = exact.map((v, i) => [v - out[i], i] as const).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  for (let k = total - out.reduce((a, b) => a + b, 0), n = 0; k > 0; k--, n++) out[order[n][1]]++;
  return out;
}

/** Minutes as people say them: "42 min", "5 h", "5 h 41 min". */
export function hoursMinutes(minutes: number): string {
  const m = Math.round(minutes), h = Math.floor(m / 60);
  return h === 0 ? `${m} min` : m % 60 ? `${h} h ${m % 60} min` : `${h} h`;
}
