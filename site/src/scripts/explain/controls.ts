// What the scripts of the charts in components/explain/ share.
import { rich } from "../../lib/explain/text";

/** The data a chart's component packed for its script. */
export const packed = <T>(fig: HTMLElement): T => JSON.parse(fig.querySelector(".explain-data")!.textContent!) as T;

/** Wire a Choices row: `go` gets the button pressed. */
export function choices(fig: HTMLElement, name: string, go: (value: string) => void) {
  const buttons = [...fig.querySelectorAll<HTMLButtonElement>(`[data-choices="${name}"] button`)];
  for (const b of buttons) {
    b.addEventListener("click", () => {
      buttons.forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      go(b.dataset.value!);
    });
  }
}

/** Set a sentence with **bold** parts (rich() escapes the rest). */
export const say = (el: Element, sentence: string) => { el.innerHTML = rich(sentence); };
/** Replace a chart's drawing with one made by its lib function, which escapes any text in it. */
export const draw = (el: Element, markup: string) => { el.innerHTML = markup; };
