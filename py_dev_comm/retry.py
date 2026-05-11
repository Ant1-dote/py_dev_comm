"""重试策略。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """命令级重试策略。"""

    attempts: int = 1
    delay: float = 0.0
    backoff: float = 1.0
    max_delay: float | None = None

    def delays(self) -> list[float]:
        """返回每次重试的等待时间。"""

        if self.attempts <= 1:
            return []
        delays: list[float] = []
        current = max(self.delay, 0.0)
        for _ in range(self.attempts - 1):
            delays.append(current)
            current *= self.backoff if self.backoff > 0 else 1.0
            if self.max_delay is not None:
                current = min(current, self.max_delay)
        return delays
