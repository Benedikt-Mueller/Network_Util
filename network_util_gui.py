
import sys
import tkinter as tk
from tkinter import messagebox, scrolledtext, filedialog
import threading
import sqlite3
import os

# Always use the directory of the main script/exe for the database
if getattr(sys, 'frozen', False):
    # Running as PyInstaller exe
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(APP_DIR, "connection_log.db")

class NetworkUtilGUI:
    def __init__(self, master):
        self.master = master
        master.title("Network Util Tool")
        master.geometry("500x400")

        self.measure_thread = None
        self.measure_stop_event = None

        self.label = tk.Label(master, text="Was möchten Sie tun?", font=("Arial", 14))
        self.label.pack(pady=10)

        self.btn_measure = tk.Button(master, text="Messung starten", width=20, command=self.toggle_measure)
        self.btn_measure.pack(pady=5)

        self.btn_view = tk.Button(master, text="Letzte 10 Einträge anzeigen", width=25, command=self.show_db)
        self.btn_view.pack(pady=5)


        self.btn_export = tk.Button(master, text="Datenbank exportieren", width=20, command=self.export_db)
        self.btn_export.pack(pady=5)

        self.btn_stats = tk.Button(master, text="Statistiken & Export", width=20, command=self.open_stats)
        self.btn_stats.pack(pady=5)

        self.btn_graph = tk.Button(master, text="Graphische Übersicht", width=20, command=self.open_graph)
        self.btn_graph.pack(pady=5)
       
    

        self.text_area = scrolledtext.ScrolledText(master, width=60, height=15, font=("Consolas", 10))
        self.text_area.pack(pady=10)
        self.text_area.config(state=tk.DISABLED)

        self.update_measure_button()
    def open_stats(self):
        try:
            from db_stats_window import StatsWindow
        except ImportError:
            messagebox.showerror("Fehler", "db_stats_window.py nicht gefunden.")
            return
        StatsWindow(self.master)
    def open_graph(self):
            try:
                from db_graph_window import GraphWindow
            except ImportError:
                messagebox.showerror("Fehler", "db_graph_window.py nicht gefunden.")
                return
            GraphWindow(self.master)
    def toggle_measure(self):
        if self.measure_thread and self.measure_thread.is_alive():
            # Stop measurement
            if self.measure_stop_event:
                self.measure_stop_event.set()
            self.measure_thread.join(timeout=5)
            self.measure_thread = None
            self.measure_stop_event = None
            self.btn_measure.config(text="Messung starten")
            messagebox.showinfo("Messung beendet", "Die Messung wurde gestoppt.")
        else:
            try:
                from connection_tool import ConnectionTool
            except ImportError:
                messagebox.showerror("Fehler", "connection_tool.py nicht gefunden oder fehlerhaft.")
                return
            self.measure_stop_event = threading.Event()
            db_file = DB_FILE
            def run_measure():
                try:
                    ConnectionTool(db_file=db_file).run(stop_event=self.measure_stop_event)
                except Exception as e:
                    self.text_area.config(state=tk.NORMAL)
                    self.text_area.insert(tk.END, f"Fehler bei der Messung: {e}\n")
                    self.text_area.config(state=tk.DISABLED)
            self.measure_thread = threading.Thread(target=run_measure, daemon=True)
            self.measure_thread.start()
            self.btn_measure.config(text="Messung beenden")
            messagebox.showinfo("Messung gestartet", "Die Messung läuft im Hintergrund.")

    def update_measure_button(self):
        # Prüfe, ob Messungsthread läuft
        if self.measure_thread and self.measure_thread.is_alive():
            self.btn_measure.config(text="Messung beenden")
        else:
            self.btn_measure.config(text="Messung starten")

    # _find_python_processes entfällt, da keine Subprozesse mehr genutzt werden

    def show_db(self):
        self.text_area.config(state=tk.NORMAL)
        self.text_area.delete(1.0, tk.END)
        if not os.path.exists(DB_FILE):
            self.text_area.insert(tk.END, "Keine Datenbank gefunden.")
        else:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT * FROM measurements ORDER BY timestamp DESC LIMIT 10")
            rows = c.fetchall()
            conn.close()
            if not rows:
                self.text_area.insert(tk.END, "Keine Daten gefunden.")
            else:
                header = f"{'Timestamp':<25} {'Target':<12} {'Latency(ms)':<12} {'Jitter(ms)':<12} {'Loss(%)':<8}\n"
                self.text_area.insert(tk.END, header)
                self.text_area.insert(tk.END, "-"*75 + "\n")
                for row in rows:
                    line = f"{row[0]:<25} {row[1]:<12} {row[2]:<12.2f} {row[3]:<12.2f} {row[4]:<8.2f}\n"
                    self.text_area.insert(tk.END, line)
        self.text_area.config(state=tk.DISABLED)

    def export_db(self):
        if not os.path.exists(DB_FILE):
            messagebox.showerror("Fehler", "Keine Datenbank gefunden.")
            return
        # Choose directory for export
        dir_path = filedialog.askdirectory(title="Wähle Export-Ordner")
        if not dir_path:
            return
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT * FROM measurements")
        rows = c.fetchall()
        conn.close()
        if not rows:
            messagebox.showinfo("Export", "Keine Daten zum Exportieren.")
            return
        # Group by day
        from collections import defaultdict
        import csv
        grouped = defaultdict(list)
        for row in rows:
            date = row[0][:10]  # YYYY-MM-DD
            grouped[date].append(row)
        for date, data in grouped.items():
            file_path = os.path.join(dir_path, f"db_dump_{date}.csv")
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "target", "latency_ms", "jitter_ms", "packet_loss"])
                writer.writerows(data)
        messagebox.showinfo("Export", f"Export abgeschlossen: {len(grouped)} Datei(en) im Ordner {dir_path}")


if __name__ == "__main__":
    root = tk.Tk()
    app = NetworkUtilGUI(root)
    def on_close():
        root.destroy()
        sys.exit(0)
    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()
