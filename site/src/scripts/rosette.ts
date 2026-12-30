// The script for components/Rosette.astro: reads out the year under the pointer, tapped, or reached with the arrow keys.
interface Data { base: string; years: string[]; text: string[]; at: [number, number][] }

/** The year at a point, given its offset from the centre: clockwise from the top. */
export function indexAt(dx: number, dy: number, n: number): number {
  const turn = (Math.atan2(dy, dx) + Math.PI / 2 + 2 * Math.PI) / (2 * Math.PI);
  return Math.round(turn * n) % n;
}

export function setupRosette(fig: HTMLElement) {
  const data = JSON.parse(fig.querySelector(".rosette-data")!.textContent!) as Data;
  const svg = fig.querySelector("svg")!;
  const spoke = fig.querySelector<SVGGElement>(".spoke")!;
  const read = fig.querySelector<HTMLElement>(".read")!;
  let current = -1;
  const show = (i: number) => {
    if (i === current) return;
    current = i;
    const [x, y] = data.at[i].map(String);
    const line = spoke.querySelector("line")!, dot = spoke.querySelector("circle")!;
    line.setAttribute("x2", x);
    line.setAttribute("y2", y);
    dot.setAttribute("cx", x);
    dot.setAttribute("cy", y);
    spoke.setAttribute("visibility", "visible");
    read.textContent = `${data.years[i]}: ${data.text[i]} real GDP growth (${data.base})`;
  };
  const point = (e: PointerEvent) => {
    const r = svg.getBoundingClientRect();
    show(indexAt(e.clientX - r.left - r.width / 2, e.clientY - r.top - r.height / 2, data.years.length));
  };
  svg.addEventListener("pointermove", point);
  svg.addEventListener("pointerdown", point);
  svg.addEventListener("keydown", (e) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    const n = data.years.length, step = e.key === "ArrowLeft" ? -1 : 1;
    show(current < 0 ? (step > 0 ? 0 : n - 1) : (current + step + n) % n);
  });
}
