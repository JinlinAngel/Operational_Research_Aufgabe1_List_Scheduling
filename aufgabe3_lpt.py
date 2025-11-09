"""Implementierung für Aufgabe 3: LPT mit List Scheduling.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Dict, List, Sequence

try:
    from .aufgabe2_list_scheduling import (
        DEFAULT_INSTANCE_ID,
        DEFAULT_JOBS,
        DEFAULT_MACHINES,
        list_scheduling,
    )
except ImportError:
    from aufgabe2_list_scheduling import (
        DEFAULT_INSTANCE_ID,
        DEFAULT_JOBS,
        DEFAULT_MACHINES,
        list_scheduling,
    )

try:  # pragma: no cover
    from .instances import Instance, find_instance, load_instances
except ImportError:  # pragma: no cover
    from instances import Instance, find_instance, load_instances

SMALL_INSTANCES_FILE = Path(__file__).resolve().parent / "AufgabeDetails" / "small_instances.yaml"

LOGGER = logging.getLogger(__name__)
LOGGER.addHandler(logging.NullHandler())


def lpt(jobs: Sequence[int], num_machines: int) -> Dict[str, List[int] | int]:
    """Verteile die Jobs mit dem LPT-Verfahren auf die Maschinen."""
    # Sortiert die Jobs absteigend (längste zuerst) und weist sie per List Scheduling den Maschinen zu.

    # Wir wandeln die Eingabe in eine Liste um, damit wir sie sortieren können.
    job_list = list(jobs)
    LOGGER.info(
        "Starte LPT mit %d Jobs auf %d Maschinen", len(job_list), num_machines
    )
    LOGGER.info("Ausgangsreihenfolge der Jobs (ns): %s", job_list)

    # Die längsten Jobs sollen zuerst dran kommen, deshalb sortieren wir absteigend.
    job_list.sort(reverse=True)
    LOGGER.info("Sortierte Jobs (LPT-Reihenfolge, ns): %s", job_list)

    # Danach nutzen wir einfach unsere List-Scheduling-Funktion aus Aufgabe 2.
    result = list_scheduling(job_list, num_machines)
    LOGGER.info("Ergebnis der LPT-Planung: %s", result)
    return result


def _configure_logging() -> None:
    # Richtet die Konsolen protokollierung (INFO etc.) ein.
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
            "Anzahl der verfügbaren Maschinen. Ohne Angabe wird der"
            f" Standardwert {DEFAULT_MACHINES} genutzt."
        ),
    )
    parser.add_argument(
        "jobs",
        type=int,
        nargs="*",
        default=None,
        help=(
            "Bearbeitungszeiten der einzelnen Jobs (ns). Wird nichts angegeben,"
            f" kommt das Beispiel {DEFAULT_JOBS} zum Einsatz."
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
    return parser.parse_args()


def main() -> None:
    # Startpunkt beim Ausführen als Skript: liest Argumente, richtet Logging ein und startet LPT.
    args = _parse_args()
    _configure_logging()

    selected_instance: Instance | None = None

    if not args.jobs or args.instance_id is not None:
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

        if small_instances:
            target_id = args.instance_id if args.instance_id is not None else DEFAULT_INSTANCE_ID
            try:
                selected_instance = find_instance(small_instances, target_id)
            except KeyError as exc:
                raise SystemExit(
                    f"Instanz-ID {target_id} wurde in {SMALL_INSTANCES_FILE} nicht gefunden."
                ) from exc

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

    LOGGER.info("Argumente eingelesen: jobs=%s, maschinen=%d", jobs, machines)
    lpt(jobs, machines)


if __name__ == "__main__":
    main()


__all__ = ["DEFAULT_JOBS", "DEFAULT_MACHINES", "lpt", "main"]
