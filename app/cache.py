import time


class SimpleTtlCache:
    """Very small TTL cache. Good enough for a demo."""
    def __init__(self, ttlSeconds: int = 300, maxSize: int = 256) -> None:
        self.ttlSeconds = ttlSeconds
        self.maxSize = maxSize
        self.store: dict[str, tuple[float, object]] = {}

    def get(self, key: str):
        # Return value if not expired; otherwise drop it.
        item = self.store.get(key)
        if not item:
            return None
        savedTs, value = item
        if time.time() - savedTs > self.ttlSeconds:
            self.store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: object) -> None:
        # Keep the store from growing forever by dropping the oldest.
        if len(self.store) >= self.maxSize:
            # drop oldest
            oldestKey = min(self.store, key=lambda k: self.store[k][0])
            self.store.pop(oldestKey, None)
        self.store[key] = (time.time(), value)


