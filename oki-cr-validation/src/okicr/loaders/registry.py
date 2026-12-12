"""Реєстр датасетів: завантаження, перевірка SHA-256, ліцензії."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional

import yaml


@dataclass
class DatasetEntry:
    """Запис реєстру одного датасету."""
    dataset_id: str
    name: str
    url: str = ""
    doi: str = ""
    version: str = ""
    license: str = "потребує уточнення"
    expected_sha256: str = ""
    actual_sha256: str = ""
    download_date: str = ""
    size_bytes: int = 0
    notes: str = ""


def compute_sha256(filepath: str | Path, chunk_size: int = 8192) -> str:
    """Обчислити SHA-256 файлу."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def verify_dataset(filepath: str | Path, expected_sha256: str) -> bool:
    """Перевірити SHA-256 завантаженого файлу."""
    if not expected_sha256:
        return True
    actual = compute_sha256(filepath)
    return actual == expected_sha256


def load_registry(registry_path: str | Path) -> Dict[str, DatasetEntry]:
    """Завантажити реєстр з YAML."""
    path = Path(registry_path)
    if not path.exists():
        return {}
    with open(path) as f:
        data = yaml.safe_load(f) or {}
    entries = {}
    for ds_id, info in data.items():
        entries[ds_id] = DatasetEntry(
            dataset_id=ds_id,
            name=info.get("name", ds_id),
            url=info.get("url", ""),
            doi=info.get("doi", ""),
            version=info.get("version", ""),
            license=info.get("license", "потребує уточнення"),
            expected_sha256=info.get("sha256", ""),
            download_date=info.get("download_date", ""),
            notes=info.get("notes", ""),
        )
    return entries


def save_registry(entries: Dict[str, DatasetEntry], registry_path: str | Path) -> None:
    """Зберегти реєстр у YAML."""
    data = {}
    for ds_id, entry in sorted(entries.items()):
        data[ds_id] = {
            "name": entry.name,
            "url": entry.url,
            "doi": entry.doi,
            "version": entry.version,
            "license": entry.license,
            "sha256": entry.expected_sha256 or entry.actual_sha256,
            "download_date": entry.download_date,
            "size_bytes": entry.size_bytes,
            "notes": entry.notes,
        }
    with open(registry_path, "w") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
