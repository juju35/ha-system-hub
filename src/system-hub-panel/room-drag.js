// The rows of the rooms put in order with the finger or the mouse, by their handle.
/** The ids of a group (`ids`) in their new order, dealt again in the places the group has in `all`: the others don't move. */
export const shDeal = (all, ids) => {
  const next = [...ids];
  return all.map((id) => (ids.includes(id) ? next.shift() : id));
};
/** A row (`row`: its selector) dragged by its handle (.rgrip) among those of its group, Escape to give up; `done` gets the rows in their order. False: not a handle. */
export const shDragRow = (ev, row, done) => {
  const grip = ev.target.closest?.('.rgrip');
  const item = grip?.closest(row);
  if (!item || ev.button || ev.isPrimary === false) return false;
  ev.preventDefault();
  const list = item.parentElement;
  const home = item.nextElementSibling;
  const grab = ev.clientY - item.getBoundingClientRect().top;
  const off = new AbortController();
  let y = ev.clientY;
  let shift = 0;
  const follow = () => {
    // Where the row is without its shift, whatever the scroll
    const top = item.getBoundingClientRect().top - shift;
    shift = y - grab - top;
    item.style.transform = `translateY(${shift}px)`;
    return item.getBoundingClientRect();
  };
  /** Under the pointer, past every row whose middle it crossed: true when it changed places. */
  const settle = () => {
    for (let moved = false; ; moved = true) {
      const box = follow();
      const [prev, next] = [item.previousElementSibling, item.nextElementSibling].map((el) => el && { el, box: el.getBoundingClientRect() });
      if (prev && box.top < prev.box.top + prev.box.height / 2) list.insertBefore(item, prev.el);
      else if (next && box.bottom > next.box.top + next.box.height / 2) list.insertBefore(next.el, item);
      else return moved;
    }
  };
  const end = () => {
    off.abort();
    item.classList.remove('drag');
    item.style.transform = '';
    done([...list.children]);
  };
  // Escape, or a gesture the browser takes over: back where it was
  const cancel = () => {
    list.insertBefore(item, home);
    end();
  };
  const on = (el, type, act, capture = false) => el.addEventListener(type, act, { capture, signal: off.signal });
  item.classList.add('drag');
  on(grip, 'pointermove', (e) => {
    y = e.clientY;
    if (settle()) item.scrollIntoView({ block: 'nearest' });
  });
  on(grip, 'pointercancel', cancel);
  on(grip, 'lostpointercapture', end);
  // The page scrolled under the pointer
  on(window, 'scroll', settle, true);
  on(window, 'keydown', (e) => {
    if (e.key !== 'Escape') return;
    e.preventDefault();
    e.stopPropagation();
    cancel();
  }, true);
  grip.setPointerCapture(ev.pointerId);
  return true;
};
