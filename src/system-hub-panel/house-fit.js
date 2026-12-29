// ── The height of the house ──
// On a computer, a building is drawn without the floors of its neighbours when the whole of it would push the bottom of the
// house out of the screen. Measured on the page, from its top; `SH_HOUSE_SLACK`: what must be left over to have the floors
// back, or a scrollbar coming and going would switch the drawing for ever.
const SH_HOUSE_SLACK = 24;
/**
 * Is the whole building too tall? `house`: its box; `last`: what stands under it (the garden), or null; `short`: is it drawn short now; `spare`: what
 * the short one saves, as a part of its width (hmHouseSvg).
 */
export const shTooTall = (house, last, { short, spare }) => {
  const box = house?.getBoundingClientRect?.();
  if (!spare || !box?.width || globalThis.innerWidth < 700) return false;
  const bottom = (last || house).getBoundingClientRect().bottom + (globalThis.scrollY || 0) + (short ? box.width * spare : 0);
  return bottom > globalThis.innerHeight - (short ? SH_HOUSE_SLACK : 0);
};
