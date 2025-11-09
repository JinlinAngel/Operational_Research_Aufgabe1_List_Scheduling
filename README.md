# Operations Research
# Aufgabe1: List Scheduling
# Autor: Cat Lam Tang (MatrikelNr: 1161546)

Dieses Projekt erhält die Lösungen zu Aufgabe 1 zum Modul Operations Research,
welches sich bei der Aufgabe 1 mit dem List Scheduling-Algorithmus befasst.

Ganze AufgabenStellung:

1: Lest euch in „Elements of Scheduling“ von Lenstra und Shmoys Kapitel 8.1 durch.
2: Implementiert den List Scheduling Ansatz.
3: Implementiert den LPT Ansatz und nutzt dabei List Scheduling als Sub-Routine.
4: Testet die Algorithmen List Scheduling und LPT mit den Testinstanzen und erstellt Diagramme 
   für die Laufzeiten und den Speicherplatz. Dabei eignen sich die kleinen Instanzen, 
   um nachzuvollziehen, ob die Algorithmen korrekt arbeiten, und die größeren Instanzen 
   für Laufzeitbeobachtungen.


- `aufgabe2_list_scheduling.py` implementiert die grundlegende
  List-Scheduling-Logik zu Aufgabe 2.
- `aufgabe3_lpt.py` baut auf Aufgabe 2 auf und sortiert die Jobs nach dem
  LPT-Verfahren (Longest Processing Time) vor. Implementiert Aufgabe 3.
- `aufgabe4_analyse.py` (Aufgabe 4): Erstellt einen kurzen LPT-Bericht und speichert Grafiken 
   (Lasten, Zuweisungen, Gantt, Schranken) sowie Performance-Benchmarks (Laufzeit/Speicher) für List Scheduling und LPT in `results/`.

Vor dem Ausführen der Python files wird automatisch versucht, die benötigten
Bibliotheken über `pip` zu installieren. Es gibt Abhängigkeiten zu libraries, 
die die Grafiken erstellen etc. erstellen.

### Zusammenfassung: Unterschied LPT vs. List Scheduling

- LPT sortiert die Jobs zuerst nach absteigender Bearbeitungszeit und führt in unseren Ergebnissen zu einer gleichmäßigeren Auslastung der Maschinen und einem geringeren Makespan.
- List Scheduling weist die Jobs in der gegebenen Reihenfolge zu, wodurch die Lastverteilung ungleichmäßiger ist und der Makespan etwas höher ausfällt.
- LPT benötigt durch den Sortierschritt minimal mehr Laufzeit und Speicher, liefert dafür aber konsistent die besseren Pläne.

## Ergebnisse

Die im Ordner `results/` erzeugten Diagramme visualisieren die Resultate der beiden Algorithmen.

## Einzelne Diagramme
![LPT Assignments](results/lpt_assignments_20251109-212744.png)  
Zeigt die Reihenfolge, in der der LPT-Algorithmus die Jobs den Maschinen zuweist.

![LPT Bounds](results/lpt_bounds_20251109-212744.png)  
Vergleicht den von LPT erreichten Makespan mit den theoretischen unteren und oberen Schranken.

![LPT Gantt](results/lpt_gantt_20251109-212744.png)  
Veranschaulicht die zeitliche Belegung der Maschinen unter LPT in einem Gantt-Diagramm.

![LPT Loads](results/lpt_loads_20251109-212744.png)  
Zeigt die Gesamtlast pro Maschine unter LPT und damit die gleichmäßige Auslastung.

![LS Assignments](results/ls_assignments_20251109-212744.png)  
Zeigt die Reihenfolge, in der das einfache List Scheduling die Jobs den Maschinen zuweist.

![LS Bounds](results/ls_bounds_20251109-212744.png)  
Vergleicht den Makespan von List Scheduling mit den theoretischen Schranken.

![LS Gantt](results/ls_gantt_20251109-212744.png)  
Veranschaulicht die Maschinenbelegung unter List Scheduling im Gantt-Diagramm.

![LS Loads](results/ls_loads_20251109-212744.png)  
Zeigt die Lastverteilung pro Maschine unter List Scheduling und macht die Ungleichverteilung sichtbar.

![Performance Memory](results/performance_memory_20251109-212747.png)  
Vergleicht den Speicherverbrauch von List Scheduling und LPT für unterschiedliche Jobanzahlen.

![Performance Runtime](results/performance_runtime_20251109-212747.png)  
Vergleicht die Laufzeiten von List Scheduling und LPT in Abhängigkeit von der Anzahl der Jobs.


