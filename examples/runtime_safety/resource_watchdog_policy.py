# Illustrative excerpt from the private AI Factory Sales OS repository (lightly edited for publication).
# It is not a complete, runnable application and is shown for portfolio review only.
# Copyright (c) 2026 Zhihao Hu. All rights reserved. No licence is granted.

"""Host resource policy for local vision-model runs (stdlib only).

Three memories are kept apart: host free RAM (the target), the Docker Desktop VM working set, and the model process /
container memory.
- Precondition: a run starts only when host free RAM leaves room for the expected growth of a model load above the
  4 GB target; otherwise it is deferred, re-checked for a bounded time, then refused.
- During a run the monitor decides STOP (kill the container, then clean up) when host free RAM falls below a hard
  floor once, stays below the target longer than a grace period, or when whole-GPU memory stays above its 12 GB target
  longer than a GPU grace period. Brief dips are not hidden: the time spent below the target is recorded."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class Policy:
    target_free_mb: int = 4096
    expected_growth_mb: int = 3072  # measured resident memory of a non-mmap 9B load plus a margin
    hard_floor_free_mb: int = 2048
    below_target_grace_s: float = 60.0
    gpu_target_mib: int = 12288
    gpu_grace_s: float = 5.0
    defer_max_s: float = 180.0
    defer_poll_s: float = 5.0

    def record(self) -> dict[str, Any]:
        return asdict(self)


def precondition(policy: Policy, free_mb: float) -> str:
    """RUN when free RAM leaves room for the expected growth above the target, else DEFER."""
    return "RUN" if free_mb >= policy.target_free_mb + policy.expected_growth_mb else "DEFER"


class Monitor:
    """Feeds samples in time order; `decision` becomes STOP (with a reason) once and stays so."""

    def __init__(self, policy: Policy) -> None:
        self.p = policy
        self.decision: str = "CONTINUE"
        self.reason: str | None = None
        self.min_free_mb: float | None = None
        self.max_gpu_mib: float | None = None
        self.below_target_s = 0.0
        self._below_since: float | None = None
        self._gpu_since: float | None = None
        self._last_t: float | None = None

    def sample(self, t: float, free_mb: float | None, gpu_mib: float | None) -> str:
        dt = 0.0 if self._last_t is None else max(0.0, t - self._last_t)
        self._last_t = t
        if free_mb is not None:
            self.min_free_mb = free_mb if self.min_free_mb is None else min(self.min_free_mb, free_mb)
            if free_mb < self.p.target_free_mb:
                self.below_target_s += dt if self._below_since is not None else 0.0
                self._below_since = t if self._below_since is None else self._below_since
                if self.decision == "CONTINUE" and t - self._below_since > self.p.below_target_grace_s:
                    self.decision, self.reason = "STOP", "HOST_FREE_RAM_BELOW_TARGET_SUSTAINED"
            else:
                self._below_since = None
            if self.decision == "CONTINUE" and free_mb < self.p.hard_floor_free_mb:
                self.decision, self.reason = "STOP", "HOST_FREE_RAM_BELOW_HARD_FLOOR"
        if gpu_mib is not None:
            self.max_gpu_mib = gpu_mib if self.max_gpu_mib is None else max(self.max_gpu_mib, gpu_mib)
            if gpu_mib > self.p.gpu_target_mib:
                self._gpu_since = t if self._gpu_since is None else self._gpu_since
                if self.decision == "CONTINUE" and t - self._gpu_since > self.p.gpu_grace_s:
                    self.decision, self.reason = "STOP", "GPU_VRAM_ABOVE_TARGET_SUSTAINED"
            else:
                self._gpu_since = None
        return self.decision

    def summary(self) -> dict[str, Any]:
        return {"decision": self.decision, "reason": self.reason, "min_host_free_mb": self.min_free_mb,
                "max_gpu_used_mib": self.max_gpu_mib, "seconds_below_free_ram_target": round(self.below_target_s, 1),
                "free_ram_target_met": self.min_free_mb is not None and self.min_free_mb >= self.p.target_free_mb,
                "gpu_target_met": self.max_gpu_mib is not None and self.max_gpu_mib <= self.p.gpu_target_mib}
