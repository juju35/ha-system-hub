"""Correlate direct automation commands without retaining service payloads."""

from collections import deque

OPPOSITE = {
    "turn_on": "turn_off",
    "turn_off": "turn_on",
    "open_cover": "close_cover",
    "close_cover": "open_cover",
    "lock": "unlock",
    "unlock": "lock",
}


class Conflicts:
    def __init__(self):
        self.sources = {}
        self.last = {}
        self.items = deque(maxlen=30)

    def start(self, context, automation):
        self.sources[context] = automation
        if len(self.sources) > 1024:
            self.sources.pop(next(iter(self.sources)))

    def command(self, context, service, targets, when):
        source = self.sources.get(context)
        if not source or service not in OPPOSITE:
            return
        for target in targets if isinstance(targets, (list, tuple)) else [targets]:
            if not isinstance(target, str) or "." not in target:
                continue
            previous = self.last.pop(target, None)
            self.last[target] = (when, source, service)
            if len(self.last) > 2048:
                self.last.pop(next(iter(self.last)))
            if not previous:
                continue
            time, other, action = previous
            gap = (when - time).total_seconds()
            if other != source and action == OPPOSITE[service] and 0 <= gap <= 5:
                self.items.appendleft(
                    {
                        "target": target,
                        "first": other,
                        "second": source,
                        "before": action,
                        "after": service,
                        "seconds": round(gap, 2),
                        "at": when.isoformat(),
                    }
                )
