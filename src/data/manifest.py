from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


VALID_SOURCES = {"local", "url"}


@dataclass(frozen=True)
class ManifestSample:
    class_name: str
    label: int
    sample_id: str
    source: str
    location: str


@dataclass(frozen=True)
class Manifest:
    version: int
    project: str
    samples: tuple[ManifestSample, ...]


def _validate_raw_manifest(data: dict[str, Any]) -> None:
    if "samples" not in data:
        raise ValueError("Manifest must contain 'samples'")

    samples = data["samples"]
    if not isinstance(samples, list):
        raise ValueError("Manifest 'samples' must be a list")
    if len(samples) < 2:
        raise ValueError("Manifest must contain at least two sample entries")

    labels = set()
    for index, sample in enumerate(samples):
        if not isinstance(sample, dict):
            raise ValueError(f"Sample at index {index} must be a mapping")

        required = {"class_name", "label", "sample_id", "source", "location"}
        missing = required.difference(sample.keys())
        if missing:
            missing_csv = ", ".join(sorted(missing))
            raise ValueError(f"Sample at index {index} missing fields: {missing_csv}")

        if sample["source"] not in VALID_SOURCES:
            raise ValueError(
                f"Invalid source '{sample['source']}' at index {index}. "
                f"Expected one of {sorted(VALID_SOURCES)}"
            )

        label = int(sample["label"])
        labels.add(label)
        if label not in (0, 1):
            raise ValueError(f"Label at index {index} must be 0 or 1")

        if not str(sample["location"]).strip():
            raise ValueError(f"Sample location at index {index} cannot be empty")

    if not {0, 1}.issubset(labels):
        raise ValueError("Manifest must include at least one sample with label 0 and at least one with label 1")


def load_manifest(path: str | Path) -> Manifest:
    manifest_path = Path(path)
    with manifest_path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}

    if not isinstance(raw, dict):
        raise ValueError("Manifest root must be a mapping")

    _validate_raw_manifest(raw)

    samples = tuple(
        ManifestSample(
            class_name=str(item["class_name"]),
            label=int(item["label"]),
            sample_id=str(item["sample_id"]),
            source=str(item["source"]),
            location=str(item["location"]),
        )
        for item in raw["samples"]
    )

    return Manifest(
        version=int(raw.get("version", 1)),
        project=str(raw.get("project", "soil_metagenomics_binary")),
        samples=samples,  # type: ignore[arg-type]
    )
