from __future__ import annotations

from typing import Any

import psutil


try:
    from transformers import TrainerCallback
except ImportError:  # pragma: no cover
    TrainerCallback = object


class MemoryUsageCallback(TrainerCallback):  # type: ignore[misc]
    """Attach current RAM usage to trainer logs."""

    def on_log(self, args: Any, state: Any, control: Any, logs: dict[str, Any] | None = None, **kwargs: Any) -> None:
        if logs is None:
            return
        process = psutil.Process()
        logs["ram_gb"] = round(process.memory_info().rss / (1024**3), 3)
