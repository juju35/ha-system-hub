// The rows of the rooms put in order with the finger or the mouse, by their handle.
/** The ids of a group (`ids`) in their new order, dealt again in the places the group has in `all`: the others don't move. */
export const shDeal = (all, ids) => {
  const next = [...ids];
  return all.map((id) => (ids.includes(id) ? next.shift() : id));
};
/** A row (`row`: its selector) dragged by its handle (.rgrip) among those of its group; `done` gets the rows in their new order. False: not a handle. */
export const shDragRow = (ev, row, done) => {
  const grip = ev.target.closest?.('.rgrip');
  const item = grip?.closest(row);
  if (!item || ev.button) return false;
  ev.preventDefault();
  const list = item.parentElement;
  const grab = ev.clientY - item.getBoundingClientRect().top;
  let shift = 0;
  const follow = (y) => {
    // Where the row is without its shift, whatever the scroll
    const top = item.getBoundingClientRect().top - shift;
    shift = y - grab - top;
    item.style.transform = `translateY(${shift}px)`;
  };
  const move = (e) => {
    follow(e.clientY);
    const box = item.getBoundingClientRect();
    const [prev, next] = [item.previousElementSibling, item.nextElementSibling].map((el) => el && { el, box: el.getBoundingClientRect() });
    if (prev && box.top < prev.box.top + prev.box.height / 2) list.insertBefore(item, prev.el);
    else if (next && box.bottom > next.box.top + next.box.height / 2) list.insertBefore(next.el, item);
    else return;
    follow(e.clientY);
    item.scrollIntoView({ block: 'nearest' });
  };
  const end = () => {
    grip.removeEventListener('pointermove', move);
    grip.removeEventListener('lostpointercapture', end);
    item.classList.remove('drag');
    item.style.transform = '';
    done([...list.children]);
  };
  item.classList.add('drag');
  grip.addEventListener('pointermove', move);
  grip.addEventListener('lostpointercapture', end);
  grip.setPointerCapture(ev.pointerId);
  return true;
};
