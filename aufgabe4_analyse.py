"""Implementierung für Aufgabe 4: Auswertung des List-Scheduling- und LPT-Algorithmus mit Berichten und Grafiken.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
import itertools
import logging
from pathlib import Path
import statistics
import time
from typing import Callable, Iterable, Sequence

import matplotlib.pyplot as plt
import tracemalloc

try:  # pragma: no cover - erleichtert die Ausführung als Skript
    from .aufgabe2_list_scheduling import (
        list_scheduling,
        DEFAULT_JOBS,
        DEFAULT_MACHINES,
    )
    from .aufgabe3_lpt import lpt
except ImportError:  # pragma: no cover
    from aufgabe2_list_scheduling import (
        list_scheduling,
        DEFAULT_JOBS,
        DEFAULT_MACHINES,
    )
    from aufgabe3_lpt import lpt

try:  # pragma: no cover
    from .instances import Instance, load_instances
except ImportError:  # pragma: no cover
    from instances import Instance, load_instances

LOGGER = logging.getLogger(__name__)
LOGGER.addHandler(logging.NullHandler())



JobGenerator = Callable[[int], Sequence[int]]

MEDIUM_INSTANCES_FILE = Path(__file__).resolve().parent / "AufgabeDetails" / "medium_instances.yaml"

# Einheit und Skalierung für Zeitangaben in Diagrammen
NS_PER_SECOND = 1_000_000_000
TIME_UNIT_LABEL = "ns"


@dataclass
class Messpunkt:
    """Speichert die gemessenen Leistungsdaten für eine Problemgröße."""

    jobs: int
    laufzeit_ls: float
    laufzeit_lpt: float
    speicher_ls: float
    speicher_lpt: float
    label: str | None = None


def _ensure_output_dir(base: Path | str) -> Path:
    # Stellt sicher, dass der Ausgabepfad existiert, und gibt ihn zurück.
    # Falls der Ordner nicht existiert, wird er inklusive fehlender Zwischenordner angelegt.
    path = Path(__file__).resolve().parent / Path(base)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _standard_jobs(n: int) -> list[int]:
    """Erzeuge deterministische Beispieljobs für ``n`` Aufgaben."""
    # Liefert eine reproduzierbare Liste von Jobdauern für n Jobs.
    return [((i * 37) % 99) + 1 for i in range(n)]


def _measure_single(
    algorithm: Callable[[Sequence[int], int], dict],
    jobs: Sequence[int],
    machines: int,
) -> tuple[int, int]:
    """Messe Laufzeit (Nanosekunden) und maximalen Speicher (Bytes)."""
    # Führt den Algorithmus einmal aus, misst die Zeit in ns und den Spitzen-Speicher via tracemalloc.

    job_copy = list(jobs)
    tracemalloc.start()
    start_ns = time.perf_counter_ns()
    algorithm(job_copy, machines)
    runtime_ns = time.perf_counter_ns() - start_ns
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return runtime_ns, peak


def _measure_algorithm(
    algorithm: Callable[[Sequence[int], int], dict],
    jobs: Sequence[int],
    machines: int,
    repeats: int,
) -> tuple[float, float]:
    """Führe mehrere Messungen aus und liefere Durchschnittswerte."""
    # Wiederholt Messungen für einen Algorithmus und mittelt Laufzeit (ns) und Spitzen-Speicher (MiB).

    runtimes: list[float] = []
    peaks: list[int] = []
    for _ in range(repeats):
        runtime, peak = _measure_single(algorithm, jobs, machines)
        runtimes.append(runtime)
        peaks.append(peak)
    return statistics.fmean(runtimes), statistics.fmean(peaks) / (1024 * 1024)


def _collect_measurements(
    job_counts: Iterable[int],
    machines: int,
    repeats: int,
    job_generator: JobGenerator,
) -> list[Messpunkt]:
    # Erzeugt Messpunkte für verschiedene Jobanzahlen (LS und LPT, Zeit+Speicher).
    messpunkte: list[Messpunkt] = []
    for n in job_counts:
        jobs = job_generator(n)
        laufzeit_ls, speicher_ls = _measure_algorithm(list_scheduling, jobs, machines, repeats)
        laufzeit_lpt, speicher_lpt = _measure_algorithm(lpt, jobs, machines, repeats)
        messpunkte.append(
            Messpunkt(
                jobs=n,
                laufzeit_ls=laufzeit_ls,
                laufzeit_lpt=laufzeit_lpt,
                speicher_ls=speicher_ls,
                speicher_lpt=speicher_lpt,
                label=None,
            )
        )
    return messpunkte


def _collect_measurements_for_instances(
    instances: Sequence[Instance],
    repeats: int,
) -> list[Messpunkt]:
    # Misst LS und LPT für konkrete Instanzen aus einer YAML-Datei.
    messpunkte: list[Messpunkt] = []
    for instance in instances:
        laufzeit_ls, speicher_ls = _measure_algorithm(
            list_scheduling, instance.jobs, instance.num_machines, repeats
        )
        laufzeit_lpt, speicher_lpt = _measure_algorithm(
            lpt, instance.jobs, instance.num_machines, repeats
        )
        messpunkte.append(
            Messpunkt(
                jobs=len(instance.jobs),
                laufzeit_ls=laufzeit_ls,
                laufzeit_lpt=laufzeit_lpt,
                speicher_ls=speicher_ls,
                speicher_lpt=speicher_lpt,
                label=f"ID {instance.id} (m={instance.num_machines})",
            )
        )
    return messpunkte


def _plot_laufzeiten(messpunkte: Sequence[Messpunkt], output: Path) -> None:
    # Zeichnet die gemessenen Laufzeiten (ns) für LS und LPT gegen die Jobanzahl.
    fig, ax = plt.subplots(figsize=(9, 5))
    x = [m.jobs for m in messpunkte]
    ax.plot(
        x,
        [m.laufzeit_ls for m in messpunkte],
        marker="o",
        label="List Scheduling",
        color="#1f77b4",
    )
    ax.plot(
        x,
        [m.laufzeit_lpt for m in messpunkte],
        marker="s",
        label="LPT",
        color="#ff7f0e",
    )
    ax.set_xlabel("Anzahl Jobs")
    ax.set_ylabel("Laufzeit (ns)")
    ax.set_title("Laufzeitvergleich: List Scheduling vs. LPT")
    ax.legend()
    ax.grid(True, linestyle=":", alpha=0.4)
    # Layout optimieren und anschließend die Grafik speichern.
    fig.tight_layout()
    fig.savefig(output)
    # Hinweis: Der Zielpfad bestimmt Name und Format (z. B. .png) der gespeicherten Datei.
    plt.close(fig)


def _plot_speicher(messpunkte: Sequence[Messpunkt], output: Path) -> None:
    # Zeichnet den gemessenen Speicherverbrauch (MiB) für LS und LPT.
    fig, ax = plt.subplots(figsize=(9, 5))
    x = [m.jobs for m in messpunkte]
    ax.plot(
        x,
        [m.speicher_ls for m in messpunkte],
        marker="o",
        label="List Scheduling",
        color="#2ca02c",
    )
    ax.plot(
        x,
        [m.speicher_lpt for m in messpunkte],
        marker="s",
        label="LPT",
        color="#d62728",
    )
    ax.set_xlabel("Anzahl Jobs")
    ax.set_ylabel("Speicher (MiB)")
    ax.set_title("Speicherverbrauch: List Scheduling vs. LPT")
    ax.legend()
    ax.grid(True, linestyle=":", alpha=0.4)
    # Layout optimieren und anschließend die Grafik speichern.
    fig.tight_layout()
    fig.savefig(output)
    # Hinweis: Der Zielpfad bestimmt Name und Format (z. B. .png) der gespeicherten Datei.
    plt.close(fig)


def _linspace_int(start: int, stop: int, count: int) -> list[int]:
    # Erzeugt eine aufsteigende Liste ganzzahliger Werte zwischen start und stop (inklusive).
    if count == 1:
        return [stop]
    step = (stop - start) / (count - 1)
    values = [round(start + i * step) for i in range(count)]
    values[0] = start
    values[-1] = stop
    for earlier, later in itertools.pairwise(values):
        if later <= earlier:
            raise ValueError("Messpunkte müssen streng aufsteigend sein")
    return values


def _plot_loads(loads: Sequence[int], output_path: Path, algo_label: str) -> None:
    # Zeichnet die Gesamtlast je Maschine als Balkendiagramm.
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar([str(i + 1) for i in range(len(loads))], loads, color="#4C72B0")
    ax.set_xlabel("Maschine")
    ax.set_ylabel("Gesamtlast (ns)")
    ax.set_title(f"{algo_label}: Last pro Maschine")
    # Layout optimieren und anschließend die Grafik speichern.
    fig.tight_layout()
    fig.savefig(output_path)
    # Hinweis: Der Zielpfad bestimmt Name und Format (z. B. .png) der gespeicherten Datei.
    plt.close(fig)


def _plot_assignments(assignments: Sequence[int], output_path: Path, algo_label: str) -> None:
    # Zeichnet die Reihenfolge der Maschinenzuweisungen je Job.
    # Wir plotten den Maschinenindex (1-basiert) je Job in der jeweiligen Reihenfolge.
    fig, ax = plt.subplots(figsize=(10, 4))
    x = list(range(1, len(assignments) + 1))
    y = [a + 1 for a in assignments]
    ax.plot(x, y, marker="o", linestyle="-", color="#55A868")
    ax.set_xlabel(f"Job-Index ({algo_label}-Reihenfolge)")
    ax.set_ylabel("Maschinen-Nummer")
    ax.set_yticks(sorted(set(y)))
    ax.set_title(f"{algo_label}: Reihenfolge der Maschinenzuweisungen")
    # Layout optimieren und anschließend die Grafik speichern.
    fig.tight_layout()
    fig.savefig(output_path)
    # Hinweis: Der Zielpfad bestimmt Name und Format (z. B. .png) der gespeicherten Datei.
    plt.close(fig)


def _plot_gantt(
    schedule: Sequence[Sequence[dict]], output_path: Path, algo_label: str
) -> None:
    """Visualisiere den erzeugten Zeitplan als Gantt-Diagramm."""
    # Stellt die Jobblöcke pro Maschine entlang der Zeit dar.

    num_machines = len(schedule)
    fig_height = max(3.0, 0.9 * num_machines)
    fig, ax = plt.subplots(figsize=(10, fig_height))
    cmap = plt.get_cmap("tab20")

    for machine_idx, jobs in enumerate(schedule):
        y_level = machine_idx + 1
        for job in jobs:
            color = cmap(job["job_position"] % cmap.N)
            ax.broken_barh(
                [(job["start"], job["duration"])],
                (y_level - 0.4, 0.8),
                facecolors=color,
            )
            ax.text(
                job["start"] + job["duration"] / 2,
                y_level,
                f"J{job['label']}\n({job['duration']} ns)",
                ha="center",
                va="center",
                fontsize=8,
                color="black",
                weight="bold",
            )

    ax.set_xlabel("Zeit (ns)")
    ax.set_ylabel("Maschine")
    ax.set_yticks(range(1, num_machines + 1))
    ax.set_ylim(0.5, num_machines + 0.5)
    ax.set_title(f"{algo_label}: Gantt-Diagramm der Maschinenbelegung")
    ax.grid(True, axis="x", linestyle="--", alpha=0.3)
    # Layout optimieren und anschließend die Grafik speichern.
    fig.tight_layout()
    fig.savefig(output_path)
    # Hinweis: Der Zielpfad bestimmt Name und Format (z. B. .png) der gespeicherten Datei.
    plt.close(fig)


def _plot_makespan_bounds(
    lower_bound: float,
    ls_bound: float,
    lpt_bound: float,
    actual_makespan: float,
    output_path: Path,
    algo_label: str,
) -> None:
    """Vergleiche empirische und theoretische Schranken grafisch."""
    # Visualisiert untere Schranke, gemessenen Makespan und die theoretischen LS-/LPT-Grenzen.

    labels = [
        "Untere Schranke",
        f"{algo_label}-Makespan",
        "LS-Grenze",
        "LPT-Grenze",
    ]
    values = [lower_bound, actual_makespan, ls_bound, lpt_bound]
    colors = ["#8172B3", "#DD8452", "#937860", "#64B5CD"]

    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(labels, values, color=colors)
    ax.set_ylabel("Zeit (ns)")
    ax.set_title(f"{algo_label}: Makespan vs. theoretische Schranken")
    ax.grid(True, axis="y", linestyle=":", alpha=0.4)

    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:.2f}",
            ha="center",
            va="bottom",
            fontsize=8,
        )

    fig.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)


def _build_schedule(
    durations: Sequence[int],
    assignments: Sequence[int],
    original_labels: Sequence[int],
    num_machines: int,
) -> list[list[dict]]:
    """Berechne Startzeiten der Jobs zur Visualisierung des Zeitplans."""
    # Leitet aus den Zuweisungen die Startzeiten je Maschine für das Gantt-Diagramm ab.

    schedule: list[list[dict]] = [[] for _ in range(num_machines)]
    end_times = [0] * num_machines

    for position, (machine, duration, label) in enumerate(
        zip(assignments, durations, original_labels)
    ):
        start = end_times[machine]
        schedule[machine].append(
            {
                "start": start,
                "duration": duration,
                "label": label,
                "job_position": position,
            }
        )
        end_times[machine] += duration

    return schedule


def fuehre_performanceanalyse_durch(
    machines: int | None,
    output_dir: Path | None,
    min_jobs: int,
    max_jobs: int,
    steps: int,
    repeats: int,
    job_generator: JobGenerator = _standard_jobs,
    instances: Sequence[Instance] | None = None,
) -> str:
    """Führe Laufzeit- und Speicherbenchmarks durch und liefere einen Bericht."""
    # Misst LS und LPT mehrfach über verschiedene Jobgrößen und speichert optional Diagramme.

    if instances:
        LOGGER.info(
            "Starte Performanceanalyse auf %d Instanzen aus medium_instances.yaml",
            len(instances),
        )
        messpunkte = _collect_measurements_for_instances(instances, repeats)
    else:
        if machines is None:
            raise ValueError("Für generierte Instanzen muss eine Maschinenanzahl angegeben werden")

        LOGGER.info(
            "Starte Performanceanalyse: min_jobs=%d, max_jobs=%d, steps=%d, repeats=%d, machines=%d",
            min_jobs,
            max_jobs,
            steps,
            repeats,
            machines,
        )

        job_counts = _linspace_int(min_jobs, max_jobs, steps)
        messpunkte = _collect_measurements(job_counts, machines, repeats, job_generator)

    lines = [""]
    lines.append("Performance-Messungen (Durchschnittswerte):")
    for punkt in messpunkte:
        beschreibung = f"{punkt.jobs} Jobs"
        if punkt.label:
            beschreibung = f"{punkt.label} – {beschreibung}"
        lines.append(
            "- {beschreibung}: Laufzeit LS {ls_time:.0f} ns, LPT {lpt_time:.0f} ns; "
            "Speicher LS {ls_mem:.3f} MiB, LPT {lpt_mem:.3f} MiB".format(
                beschreibung=beschreibung,
                ls_time=punkt.laufzeit_ls,
                lpt_time=punkt.laufzeit_lpt,
                ls_mem=punkt.speicher_ls,
                lpt_mem=punkt.speicher_lpt,
            )
        )

    gespeicherte_dateien: list[Path] = []
    if output_dir is not None:
        out_dir = _ensure_output_dir(output_dir)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        laufzeit_path = out_dir / f"performance_runtime_{timestamp}.png"
        speicher_path = out_dir / f"performance_memory_{timestamp}.png"
        _plot_laufzeiten(messpunkte, laufzeit_path)
        _plot_speicher(messpunkte, speicher_path)
        gespeicherte_dateien.extend([laufzeit_path, speicher_path])
        lines.append("")
        lines.append("Gespeicherte Performance-Diagramme:")
        for pfad in gespeicherte_dateien:
            lines.append(f"- {pfad}")
    else:
        lines.append("")
        lines.append(
            "Hinweis: --no-plots aktiviert, daher wurden keine Performance-Diagramme gespeichert."
        )

    bericht = "\n".join(lines)
    LOGGER.info("Performanceanalyse abgeschlossen.")
    return bericht


def analysiere_lpt(
    jobs: Sequence[int], num_machines: int, output_dir: Path | None = None
) -> str:
    """Erzeuge einen Bericht mit Grafiken für List Scheduling und LPT."""
    # Führt beide Algorithmen aus, berechnet Schranken und erstellt einen Bericht; optional mit Grafiken.

    job_list = list(jobs)
    LOGGER.info(
        "Erstelle Analyse für %d Jobs auf %d Maschinen", len(job_list), num_machines
    )

    # Ergebnisse der beiden Verfahren berechnen.
    ls_result = list_scheduling(job_list, num_machines)
    lpt_result = lpt(job_list, num_machines)

    zeilen: list[str] = []
    zeilen.append(f"Analyse für {len(job_list)} Jobs auf {num_machines} Maschinen")

    # List Scheduling Abschnitt
    zeilen.append("")
    zeilen.append("List Scheduling:")
    for index, gesamtzeit in enumerate(ls_result["loads"]):
        zeilen.append(f"- Maschine {index + 1}: {gesamtzeit} Zeiteinheiten")
    zeilen.append(f"- Makespan: {ls_result['makespan']} Zeiteinheiten")
    ls_assignments = ", ".join(str(maschine + 1) for maschine in ls_result["assignments"])
    zeilen.append(f"- Reihenfolge der Maschinenzuweisung: {ls_assignments}")

    # LPT Abschnitt
    zeilen.append("")
    zeilen.append("LPT:")
    for index, gesamtzeit in enumerate(lpt_result["loads"]):
        zeilen.append(f"- Maschine {index + 1}: {gesamtzeit} Zeiteinheiten")
    zeilen.append(f"- Makespan: {lpt_result['makespan']} Zeiteinheiten")
    lpt_assignments = ", ".join(str(maschine + 1) for maschine in lpt_result["assignments"])
    zeilen.append(f"- Reihenfolge der Maschinenzuweisung: {lpt_assignments}")

    # Vorbereitung für die theoretischen Schranken aus Kapitel 8.
    indexed_jobs = list(enumerate(job_list))
    indexed_jobs.sort(key=lambda item: item[1], reverse=True)
    durations_lpt = [duration for _, duration in indexed_jobs]
    labels_lpt = [index + 1 for index, _ in indexed_jobs]

    lower_bound = 0.0
    ls_bound = 0.0
    lpt_bound = 0.0
    factor_ls = None
    factor_lpt = None
    if job_list and num_machines > 0:
        average_load = sum(job_list) / num_machines
        max_job = max(job_list)
        lower_bound = max(average_load, max_job)
        # Kapitel 8: Theorem 8.1 (List Scheduling) und Theorem 8.2 (LPT)
        # liefern die folgenden Worst-Case-Grenzen für den Makespan.
        ls_bound = (2 - 1 / num_machines) * lower_bound
        lpt_bound = (4 / 3 - 1 / (3 * num_machines)) * lower_bound
        if lower_bound:
            factor_ls = ls_result["makespan"] / lower_bound
            factor_lpt = lpt_result["makespan"] / lower_bound

    if lower_bound:
        zeilen.append("")
        zeilen.append("Schranken aus Kapitel 8:")
        zeilen.append(
            f"- Untere Schranke aus durchschnittlicher Last und längstem Job: {lower_bound:.2f}"
        )
        zeilen.append(
            "- Worst-Case-Grenze für List Scheduling (2 - 1/m) * Untergrenze: "
            f"{ls_bound:.2f}"
        )
        zeilen.append(
            "- Worst-Case-Grenze für LPT (4/3 - 1/(3m)) * Untergrenze: "
            f"{lpt_bound:.2f}"
        )
        if factor_ls is not None:
            zeilen.append(
                "- Tatsächlicher LS-Faktor relativ zur Untergrenze: "
                f"{factor_ls:.3f}"
            )
        if factor_lpt is not None:
            zeilen.append(
                "- Tatsächlicher LPT-Faktor relativ zur Untergrenze: "
                f"{factor_lpt:.3f}"
            )

    schedule_lpt = _build_schedule(
        durations_lpt, lpt_result["assignments"], labels_lpt, num_machines
    )
    schedule_ls = _build_schedule(
        job_list, ls_result["assignments"], list(range(1, len(job_list) + 1)), num_machines
    )

    gespeicherte_pfade: list[Path] = []
    if output_dir is not None:
        out_dir = _ensure_output_dir(output_dir)
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")

        ls_load_fig = out_dir / f"ls_loads_{ts}.png"
        ls_assign_fig = out_dir / f"ls_assignments_{ts}.png"
        ls_gantt_fig = out_dir / f"ls_gantt_{ts}.png"
        ls_bounds_fig = out_dir / f"ls_bounds_{ts}.png"

        lpt_load_fig = out_dir / f"lpt_loads_{ts}.png"
        lpt_assign_fig = out_dir / f"lpt_assignments_{ts}.png"
        lpt_gantt_fig = out_dir / f"lpt_gantt_{ts}.png"
        lpt_bounds_fig = out_dir / f"lpt_bounds_{ts}.png"

        _plot_loads(ls_result["loads"], ls_load_fig, "List Scheduling")
        _plot_assignments(ls_result["assignments"], ls_assign_fig, "List Scheduling")
        _plot_gantt(schedule_ls, ls_gantt_fig, "List Scheduling")
        if lower_bound:
            _plot_makespan_bounds(
                lower_bound,
                ls_bound,
                lpt_bound,
                ls_result["makespan"],
                ls_bounds_fig,
                "List Scheduling",
            )
            gespeicherte_pfade.append(ls_bounds_fig)
        gespeicherte_pfade.extend([ls_load_fig, ls_assign_fig, ls_gantt_fig])

        _plot_loads(lpt_result["loads"], lpt_load_fig, "LPT")
        _plot_assignments(lpt_result["assignments"], lpt_assign_fig, "LPT")
        _plot_gantt(schedule_lpt, lpt_gantt_fig, "LPT")
        if lower_bound:
            _plot_makespan_bounds(
                lower_bound,
                ls_bound,
                lpt_bound,
                lpt_result["makespan"],
                lpt_bounds_fig,
                "LPT",
            )
            gespeicherte_pfade.append(lpt_bounds_fig)
        gespeicherte_pfade.extend([lpt_load_fig, lpt_assign_fig, lpt_gantt_fig])

        zeilen.append("")
        zeilen.append("Gespeicherte Grafiken:")
        for p in sorted(gespeicherte_pfade):
            zeilen.append(f"- {p}")

    bericht = "\n".join(zeilen)
    LOGGER.info("Erstellter Bericht:%s%s", "\n", bericht)
    return bericht


def _configure_logging() -> None:
    # Richtet die Konsolenprotokollierung (INFO etc.) ein.
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.StreamHandler()],
        force=True,
    )


def _parse_args() -> argparse.Namespace:
    # Parst die Kommandozeilenargumente für Analyse und optionale Performance.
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
        "--output-dir",
        type=Path,
        default=Path("results"),
        help="Ordner, in den Grafiken gespeichert werden (standardmäßig 'results').",
    )
    parser.add_argument(
        "--no-plots",
        action="store_true",
        help="Keine Grafiken erzeugen, nur Text auf der Konsole ausgeben.",
    )
    parser.add_argument(
        "--performance",
        action="store_true",
        help="Zusätzlich Laufzeit- und Speicherbenchmarks für LS und LPT durchführen.",
    )
    parser.add_argument(
        "--perf-min-jobs",
        type=int,
        default=10,
        help="Kleinster Problemumfang für die Performanceanalyse.",
    )
    parser.add_argument(
        "--perf-max-jobs",
        type=int,
        default=200,
        help="Größter Problemumfang für die Performanceanalyse.",
    )
    parser.add_argument(
        "--perf-steps",
        type=int,
        default=10,
        help="Anzahl gleichmäßig verteilter Messpunkte zwischen min und max.",
    )
    parser.add_argument(
        "--perf-repeats",
        type=int,
        default=3,
        help="Wie oft jede Instanz gemessen wird, um Durchschnittswerte zu bilden.",
    )
    parser.add_argument(
        "jobs",
        type=int,
        nargs="*",
        default=None,
        help=(
            "Bearbeitungszeiten der einzelnen Jobs. Wird nichts angegeben,"
            f" kommt das Beispiel {DEFAULT_JOBS} zum Einsatz."
        ),
    )
    return parser.parse_args()


def main() -> None:
    # Startpunkt beim Ausführen als Skript: liest Argumente, richtet Logging ein und führt die Analyse aus.
    args = _parse_args()
    _configure_logging()

    # Standardwerte verwenden, falls keine Argumente übergeben wurden.
    jobs = list(args.jobs) if args.jobs else DEFAULT_JOBS
    machines = args.machines if args.machines is not None else DEFAULT_MACHINES

    if args.jobs is None or len(args.jobs) == 0:
        LOGGER.info("Keine Jobs angegeben, nutze Standardwerte: jobs=%s", jobs)
    if args.machines is None:
        LOGGER.info(
            "Keine Maschinenanzahl angegeben, nutze Standardwert: maschinen=%d",
            machines,
        )

    LOGGER.info("Argumente eingelesen: jobs=%s, maschinen=%d", jobs, machines)

    output_dir = None if args.no_plots else args.output_dir
    bericht = analysiere_lpt(jobs, machines, output_dir=output_dir)
    print(bericht)

    # Performanceanalyse immer durchführen (auch ohne --performance)
    if args.perf_min_jobs <= 0 or args.perf_max_jobs <= 0:
        raise SystemExit("perf-min-jobs und perf-max-jobs müssen positiv sein")
    if args.perf_min_jobs >= args.perf_max_jobs:
        raise SystemExit("perf-min-jobs muss kleiner als perf-max-jobs sein")
    if args.perf_steps < 2:
        raise SystemExit("perf-steps muss mindestens 2 sein")
    if args.perf_repeats <= 0:
        raise SystemExit("perf-repeats muss positiv sein")

    try:
        medium_instances = load_instances(MEDIUM_INSTANCES_FILE)
    except FileNotFoundError:
        LOGGER.warning(
            "medium_instances.yaml nicht gefunden (erwartet in %s). Verwende synthetische Instanzen.",
            MEDIUM_INSTANCES_FILE,
        )
        medium_instances = []
    except ValueError as exc:
        LOGGER.warning(
            "medium_instances.yaml konnte nicht gelesen werden (%s). Verwende synthetische Instanzen.",
            exc,
        )
        medium_instances = []

    instances_for_perf: Sequence[Instance] | None = medium_instances if medium_instances else None
    if instances_for_perf:
        LOGGER.info(
            "Nutze %d vorgegebene Instanzen aus medium_instances.yaml für die Performanceanalyse.",
            len(instances_for_perf),
        )
    else:
        LOGGER.info(
            "Falle auf synthetisch generierte Instanzen zurück, da medium_instances.yaml nicht verfügbar ist."
        )

    performance_bericht = fuehre_performanceanalyse_durch(
        machines=None if instances_for_perf else machines,
        output_dir=output_dir,
        min_jobs=args.perf_min_jobs,
        max_jobs=args.perf_max_jobs,
        steps=args.perf_steps,
        repeats=args.perf_repeats,
        instances=instances_for_perf,
    )
    print(performance_bericht)


if __name__ == "__main__":
    main()


__all__ = ["lpt", "analysiere_lpt", "fuehre_performanceanalyse_durch", "main"]
