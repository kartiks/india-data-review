// Geometry of the home page's rosette (components/Rosette.astro): a yearly series drawn once round a circle, like the
// engraved rosettes on banknotes. The strong outer line is the data: its distance from the dotted ring is the year's
// value, outside for growth, inside for a fall. The fine lines inside it only blend that shape into a plaited centre.

export interface RosettePoint { year: string; value: number }
export const SIZE = 560; // viewBox units
const C = SIZE / 2;
export const ZERO_R = SIZE * 0.3; // radius of the ring that marks zero
export const PER_POINT = SIZE * 0.0135; // viewBox units per percentage point
const PER_YEAR = 3; // points on each line per year: whole, so that every year's own value is one of them
export const RINGS = 24;

/** Where a value sits: `turn` is the share of the way round, clockwise from the top. */
export function at(turn: number, value: number): [number, number] {
  const a = turn * 2 * Math.PI - Math.PI / 2, r = ZERO_R + value * PER_POINT;
  return [C + r * Math.cos(a), C + r * Math.sin(a)];
}

/** The series between its years: a closed Catmull-Rom curve through every value (so exact at each year). */
export function smooth(values: number[], u: number): number {
  const n = values.length, i = Math.floor(u), t = u - i;
  const v = (k: number) => values[((k % n) + n) % n];
  const [a, b, c, d] = [v(i - 1), v(i), v(i + 1), v(i + 2)];
  return b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)));
}

// A closed path in tenths of a unit, with relative steps: a third of the size of absolute coordinates.
function closed(steps: number, radius: (turn: number) => number): string {
  let d = "", px = 0, py = 0;
  for (let i = 0; i < steps; i++) {
    const turn = i / steps, a = turn * 2 * Math.PI - Math.PI / 2, r = radius(turn);
    const x = Math.round((C + r * Math.cos(a)) * 10), y = Math.round((C + r * Math.sin(a)) * 10);
    d += i ? `${x - px < 0 ? "" : " "}${x - px}${y - py < 0 ? "" : " "}${y - py}` : `M${x} ${y}l`;
    px = x; py = y;
  }
  return `${d}z`;
}

/** The data line. */
export const dataPath = (values: number[]) =>
  closed(values.length * PER_YEAR, (turn) => ZERO_R + smooth(values, turn * values.length) * PER_POINT);

/** The fine lines, from the plaited centre outwards. */
export const ringPaths = (values: number[]) =>
  Array.from({ length: RINGS }, (_, k) => {
    const t = k / RINGS;
    return closed(values.length * PER_YEAR, (turn) => {
      const wave = SIZE * (0.13 + 0.035 * Math.sin(18 * (turn * 2 * Math.PI) + ((k % 3) * 2 * Math.PI) / 3));
      return (1 - t) * wave + t * (ZERO_R + smooth(values, turn * values.length) * PER_POINT);
    });
  });
