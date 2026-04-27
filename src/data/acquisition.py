from __future__ import annotations

import socket
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from src.data.manifest import ManifestSample


def _filename_from_url(url: str) -> str:
    parsed = urlparse(url)
    name = Path(parsed.path).name
    return name or "sample.faa.gz"


def resolve_sample_file(
    sample: ManifestSample,
    project_root: str | Path,
    raw_dir: str | Path = "data/raw",
    timeout_seconds: int = 120,
    retry_attempts: int = 5,
) -> Path:
    project_root_path = Path(project_root)
    raw_dir_path = Path(raw_dir)
    if not raw_dir_path.is_absolute():
        raw_dir_path = project_root_path / raw_dir_path
    raw_dir_path.mkdir(parents=True, exist_ok=True)

    if sample.source == "local":
        candidate = Path(sample.location)
        if not candidate.is_absolute():
            candidate = project_root_path / candidate
        if not candidate.exists():
            raise FileNotFoundError(f"Missing local sample file: {candidate}")
        return candidate

    target_name = _filename_from_url(sample.location)
    target_path = raw_dir_path / target_name
    if target_path.exists():
        return target_path

    request = Request(sample.location, headers={"User-Agent": "soil-metagenomics-poc/0.1"})
    temp_path = target_path.with_suffix(target_path.suffix + ".part")
    last_error: Exception | None = None

    for attempt in range(1, retry_attempts + 1):
        try:
            with urlopen(request, timeout=timeout_seconds) as response:
                with temp_path.open("wb") as output:
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        output.write(chunk)

            temp_path.replace(target_path)
            return target_path
        except (HTTPError, URLError, TimeoutError, socket.timeout, ConnectionError, OSError) as exc:
            last_error = exc
            temp_path.unlink(missing_ok=True)
            if attempt == retry_attempts:
                break

            delay_seconds = min(30.0, 2.0 ** (attempt - 1))
            time.sleep(delay_seconds)

    assert last_error is not None
    raise RuntimeError(
        f"Failed to download sample after {retry_attempts} attempts: {sample.location}"
    ) from last_error
