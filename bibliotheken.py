"""Hilfsfunktionen, um die benötigten Bibliotheken zu installieren."""

import subprocess
import sys
from typing import List

# In dieser Liste stehen alle Bibliotheken, die wir brauchen.
BENOETIGTE_BIBLIOTHEKEN: List[str] = ["typing"]

# Diese Variable merkt sich, ob wir schon installiert haben.
_bibliotheken_installiert = False


def installiere_benoetigte_bibliotheken() -> None:
    """Installiere einmalig alle benötigten Bibliotheken."""

    global _bibliotheken_installiert

    # Wenn bereits installiert wurde, müssen wir nichts mehr tun.
    if _bibliotheken_installiert:
        return

    # Wir rufen pip für jede Bibliothek auf.
    for paket in BENOETIGTE_BIBLIOTHEKEN:
        subprocess.check_call([sys.executable, "-m", "pip", "install", paket])

    # Danach merken wir uns, dass alles erledigt ist.
    _bibliotheken_installiert = True


__all__ = ["installiere_benoetigte_bibliotheken"]
