"""Try a backup credential only when the provider rejects the active key."""

from web import WebError


class APIKeys:
    def __init__(self, keys):
        self.keys = keys if isinstance(keys, tuple) else (keys,) if keys else ()
        self.active = 0

    def __bool__(self):
        return bool(self.keys)

    def request(self, send, rejected):
        first = self.active
        for index in range(first, len(self.keys)):
            try:
                return send(self.keys[index])
            except WebError as problem:
                if index + 1 == len(self.keys) or not rejected(problem):
                    raise
                self.active = index + 1
