import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import os
import csv
import statistics

DB_FILE = "connection_log.db"

class StatsWindow(tk.Toplevel):
    def __init__(self, master=None):
        super().__init__(master)
        self.title("Datenbank Statistiken & Export")
        self.geometry("600x400")
        self.selected_day = tk.StringVar()
        self.selected_hour = tk.StringVar()
        self.init_ui()
        self.load_days()

    def init_ui(self):
        filter_frame = tk.Frame(self)
        filter_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(filter_frame, text="Tag (Pflicht):").pack(side=tk.LEFT)
        self.day_menu = ttk.Combobox(filter_frame, textvariable=self.selected_day, state="readonly", width=12)
        self.day_menu.pack(side=tk.LEFT, padx=5)
        self.day_menu.bind("<<ComboboxSelected>>", lambda e: self.load_hours())
        tk.Label(filter_frame, text="Stunde (optional):").pack(side=tk.LEFT, padx=(10,0))
        self.hour_menu = ttk.Combobox(filter_frame, textvariable=self.selected_hour, state="readonly", width=6)
        self.hour_menu.pack(side=tk.LEFT, padx=5)
        self.hour_menu.bind("<<ComboboxSelected>>", lambda e: self.load_data())
        tk.Button(filter_frame, text="Anzeigen", command=self.load_data).pack(side=tk.LEFT, padx=10)

        self.stats_frame = tk.Frame(self)
        self.stats_frame.pack(fill=tk.X, padx=10, pady=10)

        self.tree = ttk.Treeview(self, columns=("target", "count", "avg_latency", "min_latency", "max_latency", "avg_jitter", "loss"), show="headings")
        self.tree.heading("target", text="Target")
        self.tree.heading("count", text="Messungen")
        self.tree.heading("avg_latency", text="Ø Latenz (ms)")
        self.tree.heading("min_latency", text="Min Latenz (ms)")
        self.tree.heading("max_latency", text="Max Latenz (ms)")
        self.tree.heading("avg_jitter", text="Ø Jitter (ms)")
        self.tree.heading("loss", text="Ø Verlust (%)")
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        btn_frame = tk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Button(btn_frame, text="Exportiere gefilterte Daten", command=self.export_all).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Exportiere Auswahl (gefiltert)", command=self.export_selected).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Schließen", command=self.destroy).pack(side=tk.RIGHT, padx=5)
    def load_days(self):
        if not os.path.exists(DB_FILE):
            return
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT DISTINCT substr(timestamp,1,10) FROM measurements ORDER BY 1 DESC")
        days = [row[0] for row in c.fetchall()]
        conn.close()
        self.day_menu['values'] = days
        if days:
            self.selected_day.set(days[0])
            self.load_hours()

    def load_hours(self):
        day = self.selected_day.get()
        if not day:
            self.hour_menu['values'] = []
            self.selected_hour.set('')
            return
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT DISTINCT substr(timestamp,12,2) FROM measurements WHERE substr(timestamp,1,10)=? ORDER BY 1", (day,))
        hours = [row[0] for row in c.fetchall()]
        conn.close()
        self.hour_menu['values'] = [''] + hours
        self.selected_hour.set('')
        self.load_data()

    def load_data(self):
        if not os.path.exists(DB_FILE):
            messagebox.showerror("Fehler", "Keine Datenbank gefunden.")
            return
        day = self.selected_day.get()
        hour = self.selected_hour.get()
        if not day:
            self.tree.delete(*self.tree.get_children())
            return
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        if hour:
            c.execute("SELECT target, latency_ms, jitter_ms, packet_loss FROM measurements WHERE substr(timestamp,1,10)=? AND substr(timestamp,12,2)=?", (day, hour))
        else:
            c.execute("SELECT target, latency_ms, jitter_ms, packet_loss FROM measurements WHERE substr(timestamp,1,10)=?", (day,))
        rows = c.fetchall()
        conn.close()
        stats = {}
        for target, latency, jitter, loss in rows:
            if target not in stats:
                stats[target] = {"latencies": [], "jitters": [], "losses": []}
            if latency is not None:
                stats[target]["latencies"].append(latency)
            if jitter is not None:
                stats[target]["jitters"].append(jitter)
            if loss is not None:
                stats[target]["losses"].append(loss)
        self.tree.delete(*self.tree.get_children())
        for target, d in stats.items():
            count = len(d["latencies"])
            avg_latency = statistics.mean(d["latencies"]) if d["latencies"] else 0
            min_latency = min(d["latencies"]) if d["latencies"] else 0
            max_latency = max(d["latencies"]) if d["latencies"] else 0
            avg_jitter = statistics.mean(d["jitters"]) if d["jitters"] else 0
            avg_loss = statistics.mean(d["losses"]) if d["losses"] else 0
            self.tree.insert("", tk.END, values=(target, count, f"{avg_latency:.2f}", f"{min_latency:.2f}", f"{max_latency:.2f}", f"{avg_jitter:.2f}", f"{avg_loss:.2f}"))

    def export_all(self):
        day = self.selected_day.get()
        hour = self.selected_hour.get()
        if not day:
            messagebox.showwarning("Fehler", "Bitte wähle einen Tag aus.")
            return
        filename = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if filename:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            if hour:
                c.execute("SELECT * FROM measurements WHERE substr(timestamp,1,10)=? AND substr(timestamp,12,2)=?", (day, hour))
            else:
                c.execute("SELECT * FROM measurements WHERE substr(timestamp,1,10)=?", (day,))
            rows = c.fetchall()
            conn.close()
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "target", "latency_ms", "jitter_ms", "packet_loss"])
                writer.writerows(rows)
            messagebox.showinfo("Export", f"Gefilterte Daten exportiert nach {filename}")

    def export_selected(self):
        day = self.selected_day.get()
        hour = self.selected_hour.get()
        selected = self.tree.selection()
        if not day:
            messagebox.showwarning("Fehler", "Bitte wähle einen Tag aus.")
            return
        if not selected:
            messagebox.showwarning("Keine Auswahl", "Bitte wählen Sie mindestens einen Target aus.")
            return
        targets = [self.tree.item(i)["values"][0] for i in selected]
        filename = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if filename:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            qmarks = ','.join('?' for _ in targets)
            if hour:
                c.execute(f"SELECT * FROM measurements WHERE substr(timestamp,1,10)=? AND substr(timestamp,12,2)=? AND target IN ({qmarks})", (day, hour, *targets))
            else:
                c.execute(f"SELECT * FROM measurements WHERE substr(timestamp,1,10)=? AND target IN ({qmarks})", (day, *targets))
            rows = c.fetchall()
            conn.close()
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "target", "latency_ms", "jitter_ms", "packet_loss"])
                writer.writerows(rows)
            messagebox.showinfo("Export", f"Exportiert nach {filename}")

# To use this window, import and call StatsWindow(master) from your main GUI.
if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    StatsWindow(root)
    root.mainloop()
