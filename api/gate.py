"""Pure-Python gate logic (no web framework imports, so it is unit-testable)."""
import hashlib
import hmac
import os
import re
import threading
import time
from collections import defaultdict, deque

ITERATIONS = 310_000

SUCCESS_TEXT = (
    "по3дравляю чт0 ты тут.\n"
    "Ты од1н 1з н3мног1х кто ока3алсR зд3сь.\n"
    "\n"
    "Нап1ши вл@дельцу в л1чку @morphynne и п0луч1 награду.\n"
    "\n"
    "Награда: 3 года подписки GhostSee (1095 дней)."
)


def normalize(value: str) -> str:
    """Lowercase, ё->е, any non-alphanumeric run becomes a single hyphen."""
    value = value.strip().lower().replace("ё", "е")
    return "-".join(re.findall(r"[0-9a-zа-я]+", value))


def make_hash(password: str, salt: bytes = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", normalize(password).encode(), salt, ITERATIONS)
    return f"{salt.hex()}:{digest.hex()}"


def verify(password: str, encoded: str) -> bool:
    try:
        salt_hex, digest_hex = encoded.split(":", 1)
        salt, expected = bytes.fromhex(salt_hex), bytes.fromhex(digest_hex)
    except (ValueError, TypeError, AttributeError):
        return False
    actual = hashlib.pbkdf2_hmac("sha256", normalize(password).encode(), salt, ITERATIONS)
    return hmac.compare_digest(actual, expected)


class Limiter:
    """Sliding-window limiter: per client key and global.

    The per-client key can be spoofed through forwarding headers, so the global cap is the
    real brute-force barrier; the per-client cap only keeps one honest user from using it all."""

    def __init__(self, per_key=10, window=300, global_limit=300):
        self.per_key, self.window, self.global_limit = per_key, window, global_limit
        self._keys = defaultdict(deque)
        self._all = deque()
        self._lock = threading.Lock()

    def allow(self, key: str, now: float = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            while self._all and now - self._all[0] > self.window:
                self._all.popleft()
            if len(self._all) >= self.global_limit:
                return False
            bucket = self._keys[key]
            while bucket and now - bucket[0] > self.window:
                bucket.popleft()
            if len(bucket) >= self.per_key:
                return False
            bucket.append(now)
            self._all.append(now)
            if len(self._keys) > 5000:  # drop empty / stale buckets
                for k in [k for k, v in self._keys.items() if not v or now - v[-1] > self.window]:
                    del self._keys[k]
            return True
