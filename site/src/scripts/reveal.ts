// Charts and bars draw themselves once as they scroll into view: the class starts the animation (styles/global.css) and
// comes off when it is over, so a chart redrawn later (PickLines) does not play it again. Anything already on the screen
// when the page opens stays still: it has been seen.
const PLAY_MS = 1600;

export function setupReveal(els: Iterable<Element> = document.querySelectorAll("figure.chart, figure.explain, .barlist, .gaps")) {
  if (!("IntersectionObserver" in window) || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  let opening = true;
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (!e.isIntersecting) continue;
      io.unobserve(e.target);
      if (opening) continue;
      e.target.classList.add("go");
      setTimeout(() => e.target.classList.remove("go"), PLAY_MS);
    }
    opening = false; // the first call reports every element's starting position
  });
  for (const el of els) io.observe(el);
}
setupReveal();
