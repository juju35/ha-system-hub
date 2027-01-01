"""Correlate direct automation commands without retaining service payloads."""

from collections import OrderedDict

OPPOSITE = {
    "turn_on": "turn_off",
    "turn_off": "turn_on",
    "open_cover": "close_cover",
    "close_cover": "open_cover",
    "lock": "unlock",
    "unlock": "lock",
}


MAX_ITEMS = 30


class Conflicts:
    def __init__(self):
        self.sources = {}
        self.last = {}
        self._found = OrderedDict()

    @property
    def items(self):
        """One per entity and pair of automations, the latest first."""
        return list(reversed(self._found.values()))

    def start(self, context, automation):
        self.sources[context] = automation
        if len(self.sources) > 1024:
            self.sources.pop(next(iter(self.sources)))

    def command(self, context, service, targets, when):
        if service not in OPPOSITE and service != "toggle":
            return
        source = self.sources.get(context)
        for target in targets if isinstance(targets, (list, tuple)) else [targets]:
            if not isinstance(target, str) or "." not in target:
                continue
            previous = self.last.pop(target, None)
            # Someone else's command (a person, another automation) comes between: nothing to compare the next one with
            if not source or service == "toggle":
                continue
            self.last[target] = (when, source, service)
            if len(self.last) > 2048:
                self.last.pop(next(iter(self.last)))
            if not previous:
                continue
            time, other, action = previous
            gap = (when - time).total_seconds()
            if other != source and action == OPPOSITE[service] and 0 <= gap <= 5:
                key = (target, *sorted((other, source)))
                seen = self._found.pop(key, None)
                self._found[key] = {
                    "target": target,
                    "first": other,
                    "second": source,
                    "before": action,
                    "after": service,
                    "seconds": round(gap, 2),
                    "at": when.isoformat(),
                    "count": seen["count"] + 1 if seen else 1,
                }
                if len(self._found) > MAX_ITEMS:
                    self._found.popitem(last=False)
