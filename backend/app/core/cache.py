import json
import threading
import time
from typing import Any, Optional
from app.core.config import get_settings

settings = get_settings()


class TTLCache:
    """Uses Redis when configured & reachable; otherwise thread-safe in-memory TTL cache."""

    def __init__(self) -> None:
        self._memory: dict[str, tuple[float, Any]] = {}
        self._lock = threading.Lock()
        self._redis = None
        self.backend_name = "memory"
        self._init_redis()

    def _init_redis(self) -> None:
        if not settings.REDIS_URL:
            return
        try:
            import redis  # type: ignore

            client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            client.ping()
            self._redis = client
            self.backend_name = "redis"
        except Exception:
            self._redis = None
            self.backend_name = "memory"

    def get(self, key: str) -> Optional[Any]:
        if self._redis is not None:
            try:
                raw = self._redis.get(key)
                return json.loads(raw) if raw is not None else None
            except Exception:
                pass
        with self._lock:
            item = self._memory.get(key)
            if item is None:
                return None
            expires_at, value = item
            if time.time() > expires_at:
                del self._memory[key]
                return None
            return value

    def get_stale(self, key: str) -> Optional[Any]:
        """Return last known cached value even if expired, clearly marked for stale fallback."""
        stale_key = f"stale:{key}"
        if self._redis is not None:
            try:
                raw = self._redis.get(stale_key)
                return json.loads(raw) if raw is not None else None
            except Exception:
                pass
        with self._lock:
            item = self._memory.get(stale_key)
            return item[1] if item else None

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        if self._redis is not None:
            try:
                serialized = json.dumps(value, default=str)
                self._redis.setex(key, ttl_seconds, serialized)
                self._redis.setex(f"stale:{key}", max(ttl_seconds * 24, 86400), serialized)
                return
            except Exception:
                pass
        with self._lock:
            now = time.time()
            self._memory[key] = (now + ttl_seconds, value)
            self._memory[f"stale:{key}"] = (now + max(ttl_seconds * 24, 86400), value)
            # Prune old keys softly
            if len(self._memory) > 2000:
                expired = [k for k, (exp, _) in self._memory.items() if now > exp]
                for k in expired[:500]:
                    self._memory.pop(k, None)

    def delete(self, key: str) -> None:
        if self._redis is not None:
            try:
                self._redis.delete(key)
            except Exception:
                pass
        with self._lock:
            self._memory.pop(key, None)


cache = TTLCache()
