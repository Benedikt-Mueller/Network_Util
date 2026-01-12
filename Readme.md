# Network Util

Network Util ist ein Python-basiertes Tool zur Überwachung und Analyse von Netzwerkverbindungen. Es misst regelmäßig die Latenz, den Jitter und den Paketverlust zu verschiedenen Zielen (z.B. Router, Cloudflare, Google) und speichert die Ergebnisse in einer lokalen SQLite-Datenbank.

## Features
- Automatische Messung der Netzwerkqualität alle 10 Sekunden
- Übersichtliche GUI zur Steuerung und Auswertung
- Statistiken und grafische Auswertung pro Tag und optional pro Stunde
- Export der Messdaten als CSV-Dateien (pro Tag und gefiltert)
- Einfache Installation und Nutzung unter Windows

## Nutzung
1. Starte die Anwendung mit `python network_util_gui.py`.
2. Wähle im Hauptfenster die gewünschte Funktion:
   - Messung starten/beenden
   - Letzte 10 Einträge anzeigen
   - Statistiken & Export (pro Tag/Stunde)
   - Graphische Übersicht (pro Tag/Stunde)
   - Datenbank-Export (CSV pro Tag)

## Standalone-Programm erstellen
Standardmäßig kommt Network-Util nur als Python-Projekt. Solltest du jedoch eine Standalone-Version `(.exe)` benötigen, kann dieser mittels pyinstaller erstellt werden.
1. Virtuelle Python-Umgebung erstellen, falls nicht bereits geschehen
2. Umgebung aktivieren
3. PyInstaller installieren: `pip install pyinstaller`
4. `.exe` erzeugen: pyinstaller --noconfirm --onefile --windowed network_util_gui.py
5. Fertig. Die `.exe` liegt nun in `dist\network_util_gui.exe`

## Voraussetzungen
- Python 3.8+
- Benötigte Pakete: `tkinter`, `matplotlib`, `psutil`, `pythonping`

## Hinweis
Die Anwendung ist für lokale Netzwerkanalyse und -überwachung gedacht und speichert keine Daten außerhalb des lokalen Systems.
