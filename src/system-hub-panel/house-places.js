// Where each room is drawn in Devices → House.
/**
 * Where the rooms are drawn: `levels`, from top to bottom ({ name, under, rooms }), with what the settings say. `of(room)`
 * gives its { id, kind, loose (on no floor), basement (true, false, undefined: automatic) }; `order`: the ids, the first
 * on the left. A cellar on no floor is in the basement by itself, an attic is over every floor. `auto`: the ids of the
 * rooms that are in the basement when nothing is said.
 */
export const shPlace = (levels, order, of) => {
  const auto = new Set();
  const moved = [[], []];
  const out = levels
    .map((l) => ({
      ...l,
      rooms: l.rooms.filter((r) => {
        const { id, kind, loose, basement } = of(r);
        const told = l.under || (kind === 'cellar' && !!loose);
        if (told) auto.add(id);
        const under = basement ?? told;
        if (under !== l.under) moved[under ? 1 : 0].push(r);
        return under === l.under;
      }),
    }))
    .filter((l) => l.rooms.length);
  for (const [n, rooms] of moved.entries()) {
    if (!rooms.length) continue;
    const under = n === 1;
    const near = under ? out.find((l) => l.under) : out.findLast((l) => !l.under);
    if (near) near.rooms.push(...rooms);
    else out[under ? 'push' : 'unshift']({ name: '', under, rooms });
  }
  const rank = new Map(order.map((id, n) => [id, n]));
  const at = (r) => rank.get(of(r).id) ?? order.length;
  for (const l of out) l.rooms.sort((a, b) => at(a) - at(b));
  const high = out.filter((l) => !l.under).flatMap((l) => l.rooms);
  const attic = out.flatMap((l) => l.rooms).length > 1 && high.find((r) => of(r).kind === 'attic');
  if (!attic) return { levels: out, auto };
  const rest = out.map((l) => ({ ...l, rooms: l.rooms.filter((r) => r !== attic) })).filter((l) => l.rooms.length);
  return { levels: [{ name: '', attic: true, under: false, rooms: [attic] }, ...rest], auto };
};
/** The ids of every level, `id` one place to the left (-1) or to the right (1) on its own. */
export const shMove = (levels, id, by) => levels.flatMap((ids) => {
  const from = ids.indexOf(id);
  const to = from + by;
  if (from < 0 || to < 0 || to >= ids.length) return ids;
  const next = [...ids];
  [next[from], next[to]] = [next[to], next[from]];
  return next;
});
