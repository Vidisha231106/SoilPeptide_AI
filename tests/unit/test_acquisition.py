from __future__ import annotations

from pathlib import Path
from urllib.error import URLError

from src.data.acquisition import resolve_sample_file
from src.data.manifest import ManifestSample


class _DummyResponse:
    def __init__(self, payload: bytes) -> None:
        self.payload = payload
        self.offset = 0

    def __enter__(self) -> "_DummyResponse":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        return None

    def read(self, size: int) -> bytes:
        if self.offset >= len(self.payload):
            return b""
        chunk = self.payload[self.offset : self.offset + size]
        self.offset += size
        return chunk


def test_resolve_sample_file_local_path(tmp_path: Path) -> None:
    raw_file = tmp_path / "raw" / "sample.faa.gz"
    raw_file.parent.mkdir(parents=True, exist_ok=True)
    raw_file.write_bytes(b"test")

    sample = ManifestSample(
        class_name="low_soc",
        label=0,
        sample_id="S1",
        source="local",
        location=str(raw_file),
    )

    resolved = resolve_sample_file(sample=sample, project_root=tmp_path)
    assert resolved == raw_file


def test_resolve_sample_file_url_retries_then_succeeds(tmp_path: Path, monkeypatch) -> None:
    attempts = {"count": 0}

    def fake_urlopen(request, timeout):
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise URLError("temporary network error")
        return _DummyResponse(b">r1\nACDE\n")

    monkeypatch.setattr("src.data.acquisition.urlopen", fake_urlopen)
    monkeypatch.setattr("src.data.acquisition.time.sleep", lambda _: None)

    sample = ManifestSample(
        class_name="high_soc",
        label=1,
        sample_id="S2",
        source="url",
        location="https://example.org/high.faa.gz",
    )

    resolved = resolve_sample_file(
        sample=sample,
        project_root=tmp_path,
        raw_dir=tmp_path / "raw",
        timeout_seconds=1,
        retry_attempts=3,
    )

    assert attempts["count"] == 3
    assert resolved.exists()
    assert resolved.read_bytes() == b">r1\nACDE\n"
