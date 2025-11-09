"""Hilfsfunktionen zum Laden der Instanzdefinitionen aus YAML-Dateien."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Sequence


@dataclass(frozen=True)
class Instance:
    """Repräsentiert eine einzelne Scheduling-Instanz."""

    id: int
    num_machines: int
    jobs: List[int]


def load_instances(path: str | Path) -> list[Instance]:
    """Lade alle Instanzen aus der angegebenen YAML-Datei."""

    resolved_path = Path(path)
    if not resolved_path.is_absolute():
        resolved_path = Path(__file__).resolve().parent / resolved_path

    if not resolved_path.exists():
        raise FileNotFoundError(f"Instanzdatei wurde nicht gefunden: {resolved_path}")

    raw_instances: list[dict[str, str]] = []
    current: dict[str, str] = {}

    lines = resolved_path.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith("---"):
            if current:
                raw_instances.append(current)
                current = {}
            i += 1
            continue

        if ":" not in line:
            raise ValueError(f"Unerwartete Zeile in {resolved_path}: {lines[i]!r}")

        key, remainder = line.split(":", 1)
        key = key.strip()
        value = remainder.strip()

        if key == "jobs":
            jobs_parts = [value]
            while jobs_parts[-1].count("[") != jobs_parts[-1].count("]"):
                i += 1
                if i >= len(lines):
                    raise ValueError(
                        f"Unvollständige Job-Liste in {resolved_path}: {' '.join(jobs_parts)}"
                    )
                jobs_parts.append(lines[i].strip())
            value = " ".join(jobs_parts)

        current[key] = value
        i += 1

    if current:
        raw_instances.append(current)

    instances: list[Instance] = []
    for document in raw_instances:
        try:
            instance_id = int(document["id"])
            num_machines = int(document["num_machines"])
            jobs_raw = document["jobs"].strip()
        except KeyError as exc:
            raise ValueError(
                f"Fehlendes Feld in Instanzdefinition {document!r} aus {resolved_path}"
            ) from exc

        if not jobs_raw.startswith("[") or not jobs_raw.endswith("]"):
            raise ValueError(
                f"Jobliste hat unerwartetes Format in {resolved_path}: {jobs_raw!r}"
            )

        jobs_entries = [entry.strip() for entry in jobs_raw[1:-1].split(",") if entry.strip()]
        try:
            jobs = [int(entry) for entry in jobs_entries]
        except ValueError as exc:
            raise ValueError(
                f"Jobliste enthält keine Ganzzahlen in {resolved_path}: {jobs_entries!r}"
            ) from exc

        instances.append(Instance(id=instance_id, num_machines=num_machines, jobs=jobs))

    return instances


def find_instance(instances: Sequence[Instance], instance_id: int) -> Instance:
    """Suche eine Instanz mit der angegebenen ID in ``instances``."""

    for instance in instances:
        if instance.id == instance_id:
            return instance
    raise KeyError(f"Instanz mit ID {instance_id} wurde nicht gefunden.")


def ensure_unique_ids(instances: Iterable[Instance]) -> None:
    """Stellt sicher, dass jede Instanz-ID höchstens einmal vorkommt."""

    seen: set[int] = set()
    for instance in instances:
        if instance.id in seen:
            raise ValueError(f"Instanz-ID {instance.id} kommt mehrfach vor.")
        seen.add(instance.id)


__all__ = ["Instance", "load_instances", "find_instance", "ensure_unique_ids"]

