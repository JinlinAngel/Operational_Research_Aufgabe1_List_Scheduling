"""Implementierung für Aufgabe 2: List Scheduling.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Dict, List, Sequence

try:  # pragma: no cover - erleichtert relative/absolute Importe
    from .instances import Instance, find_instance, load_instances
except ImportError:  # pragma: no cover
    from instances import Instance, find_instance, load_instances

DEFAULT_MACHINES = 3
DEFAULT_JOBS = [6, 2, 7, 3, 5]
DEFAULT_INSTANCE_ID = 0

SMALL_INSTANCES_FILE = Path(__file__).resolve().parent / "AufgabeDetails" / "small_instances.yaml"

try:  # Versuche, die Defaults aus den YAML-Instanzen zu beziehen.
    _SMALL_INSTANCES = load_instances(SMALL_INSTANCES_FILE)
    if _SMALL_INSTANCES:
        DEFAULT_INSTANCE_ID = _SMALL_INSTANCES[0].id
        DEFAULT_MACHINES = _SMALL_INSTANCES[0].num_machines
        DEFAULT_JOBS = list(_SMALL_INSTANCES[0].jobs)
except (FileNotFoundError, ValueError):  # pragma: no cover - defensive Fallbacks
    _SMALL_INSTANCES: list[Instance] = []

LOGGER = logging.getLogger(__name__)
LOGGER.addHandler(logging.NullHandler())


def list_scheduling(jobs: Sequence[int], num_machines: int) -> Dict[str, List[int] | int]:
    """Teile die Jobs mit der List-Scheduling-Methode auf die Maschinen auf."""
    # Verteilt jeden Job der aktuell am wenigsten ausgelasteten Maschine und gibt Zuweisungen, Lasten und Makespan zurück.

    LOGGER.info(
        "Starte List Scheduling mit %d Jobs auf %d Maschinen", len(jobs), num_machines
    )

    # Wir prüfen zuerst, ob die Eingaben sinnvoll sind.
    if num_machines <= 0:
        LOGGER.error("Ungültige Maschinenanzahl: %d", num_machines)
        raise ValueError("Es muss mindestens eine Maschine geben")
    if len(jobs) == 0:
        LOGGER.error("Leere Jobliste übergeben")
        raise ValueError("Es muss mindestens einen Job geben")

    loads: List[int] = [0] * num_machines  # Speichert, wie viel Arbeit jede Maschine hat.
    assignments: List[int] = []  # Speichert, welche Maschine jeden Job bekommt.

    for index, duration in enumerate(jobs):
        LOGGER.info("Verarbeite Job %d mit Dauer %d ns", index + 1, duration)

        # Negative Zeiten sind nicht erlaubt.
        if duration < 0:
            LOGGER.error("Job %d hat eine negative Dauer: %d ns", index + 1, duration)
            raise ValueError("Job-Dauern dürfen nicht negativ sein")

        # Wir suchen die Maschine mit der aktuell kleinsten Auslastung.
        best_machine = 0
        for i in range(1, num_machines):
            if loads[i] < loads[best_machine]:
                best_machine = i

        LOGGER.debug(
            "Beste Maschine für Job %d ist %d (aktuelle Lasten (ns): %s)",
            index + 1,
            best_machine,
            loads,
        )

        # Wir planen den Job auf dieser Maschine ein.
        previous_load = loads[best_machine]
        loads[best_machine] += duration
        assignments.append(best_machine)
        LOGGER.info(
            "Job %d auf Maschine %d zugewiesen (Last vorher: %d ns, nachher: %d ns)",
            index + 1,
            best_machine + 1,
            previous_load,
            loads[best_machine],
        )

    # Der Makespan ist die größte Auslastung aller Maschinen.
    makespan = max(loads) if loads else 0
    LOGGER.info("Berechneter Makespan: %d ns", makespan)

    # Wir geben alle interessanten Daten als Wörterbuch zurück.
    result = {
        "assignments": assignments,
        "loads": loads,
        "makespan": makespan,
    }
    LOGGER.info("Endergebnis: %s", result)
    return result

# Basis Funktion fürs Loggen der Laufzeit:
def _configure_logging() -> None:
    # Richtet die Konsolenprotokollierung (INFO etc.) ein.
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.StreamHandler()],
        force=True,
    )


def _parse_args() -> argparse.Namespace:
    # Parst die Kommandozeilenargumente für Maschinenzahl und Jobs.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--machines",
        type=int,
        default=None,
        help=(
            "Anzahl der verfügbaren Maschinen. Wird kein Wert angegeben,"
            f" werden automatisch {DEFAULT_MACHINES} Maschinen verwendet."
        ),
    )
    parser.add_argument(
        "--instance-id",
        type=int,
        default=None,
        help=(
            "ID einer Instanz aus small_instances.yaml. Ohne Angabe wird die"
            " Standardinstanz mit ID"
            f" {DEFAULT_INSTANCE_ID} genutzt, sofern keine Jobs übergeben werden."
        ),
    )
    parser.add_argument(
        "jobs",
        type=int,
        nargs="*",
        default=None,
        help=(
            "Bearbeitungszeiten der einzelnen Jobs (ns). Ohne Angabe wird"
            f" die Beispielmenge {DEFAULT_JOBS} genutzt."
        ),
    )
    return parser.parse_args()


def main() -> None:
    # Startpunkt beim Ausführen als Skript: liest Argumente, richtet Logging ein und startet die Planung.
    args = _parse_args()
    _configure_logging()

    selected_instance: Instance | None = None

    # Instanzdatei laden, falls benötigt.
    if not args.jobs or args.instance_id is not None:
        if not _SMALL_INSTANCES:
            try:
                small_instances = load_instances(SMALL_INSTANCES_FILE)
            except FileNotFoundError:
                LOGGER.warning(
                    "Instanzdatei %s nicht gefunden, verwende statische Standardwerte.",
                    SMALL_INSTANCES_FILE,
                )
                small_instances = []
            except ValueError as exc:
                LOGGER.warning(
                    "Instanzdatei %s konnte nicht gelesen werden (%s). Verwende statische Standardwerte.",
                    SMALL_INSTANCES_FILE,
                    exc,
                )
                small_instances = []
        else:
            small_instances = _SMALL_INSTANCES

        if small_instances:
            target_id = args.instance_id if args.instance_id is not None else DEFAULT_INSTANCE_ID
            try:
                selected_instance = find_instance(small_instances, target_id)
            except KeyError as exc:
                raise SystemExit(
                    f"Instanz-ID {target_id} wurde in {SMALL_INSTANCES_FILE} nicht gefunden."
                ) from exc

    # Standardwerte verwenden, falls keine Argumente übergeben wurden.
    if args.jobs:
        jobs = list(args.jobs)
    elif selected_instance is not None:
        jobs = list(selected_instance.jobs)
    else:
        jobs = DEFAULT_JOBS

    if args.machines is not None:
        machines = args.machines
    elif selected_instance is not None:
        machines = selected_instance.num_machines
    else:
        machines = DEFAULT_MACHINES

    # Nutzerfreundliche Hinweise zu verwendeten Defaults.
    if args.jobs is None or len(args.jobs) == 0:
        if selected_instance is not None:
            LOGGER.info(
                "Keine Jobs angegeben, verwende Instanz %d aus %s: jobs=%s",
                selected_instance.id,
                SMALL_INSTANCES_FILE,
                jobs,
            )
        else:
            LOGGER.info("Keine Jobs angegeben, nutze Standardwerte: jobs=%s", jobs)
    if args.machines is None:
        LOGGER.info(
            "Keine Maschinenanzahl angegeben, nutze %s: maschinen=%d",
            (
                f"Instanzwert (ID {selected_instance.id})"
                if selected_instance is not None
                else "Standardwert"
            ),
            machines,
        )

    # Zusammenfassung der Eingaben und Ausführen des Algorithmus.
    LOGGER.info("Argumente eingelesen: jobs=%s, maschinen=%d", jobs, machines)
    list_scheduling(jobs, machines)


if __name__ == "__main__":
    main()


__all__ = [
    "DEFAULT_MACHINES",
    "DEFAULT_JOBS",
    "DEFAULT_INSTANCE_ID",
    "list_scheduling",
    "main",
]
