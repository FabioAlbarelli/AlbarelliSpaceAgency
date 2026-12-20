"""Append-only command journal, local to telemetry. Never includes browser tokens."""
from collections import deque
import json
from uuid import uuid4

from .asa import now


class Journal:
    def __init__(self, data):
        self.path = data/"commands"/"manual.jsonl"
        self.recent = deque(maxlen=25)
        self.error = False

    def add(self, row, vessel_id, origin, action, value, result, reason="", observed=None, uid=None, release_kind=None, trigger=None):
        uid = uid or uuid4().hex
        item = {key: row.get(key) for key in
                ("mission", "vessel", "revision", "session", "ut", "met", "version")}
        item.update(id=uid, utc=now(), vessel_id=vessel_id, origin=origin,
                    command=action, requested=value, observed=observed, result=result, reason=reason)
        if release_kind:
            item.update(release_kind=release_kind, trigger=trigger)
        self.recent.appendleft(item)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf8") as file:
                file.write(json.dumps(item, ensure_ascii=False, allow_nan=False)+"\n")
            self.error = False
        except (OSError, ValueError, TypeError):
            self.error = True
        return uid
