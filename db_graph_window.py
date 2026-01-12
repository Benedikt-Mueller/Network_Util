import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import os
import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates




class GraphWindow(tk.Toplevel):
    def __init__(self, master=None, db_file=None):
        super().__init__(master)
        self.title("Graphische Übersicht")
        self.geometry("900x600")
        self.selected_day = tk.StringVar()
        self.selected_hour = tk.StringVar()
        self.db_file = db_file or "connection_log.db"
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
        self.hour_menu.bind("<<ComboboxSelected>>", lambda e: self.update_graph())
        tk.Button(filter_frame, text="Anzeigen", command=self.update_graph).pack(side=tk.LEFT, padx=10)

        self.fig, self.ax = plt.subplots(figsize=(10,4))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def load_days(self):
        if not os.path.exists(self.db_file):
            return
        conn = sqlite3.connect(self.db_file)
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
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        c.execute("SELECT DISTINCT substr(timestamp,12,2) FROM measurements WHERE substr(timestamp,1,10)=? ORDER BY 1", (day,))
        hours = [row[0] for row in c.fetchall()]
        conn.close()
        self.hour_menu['values'] = [''] + hours
        self.selected_hour.set('')
        self.update_graph()

    def load_targets(self, day, hour=None):
        if not os.path.exists(self.db_file):
            messagebox.showerror("Fehler", "Keine Datenbank gefunden.")
            return []
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        if hour:
            c.execute("SELECT DISTINCT target FROM measurements WHERE substr(timestamp,1,10)=? AND substr(timestamp,12,2)=?", (day, hour))
        else:
            c.execute("SELECT DISTINCT target FROM measurements WHERE substr(timestamp,1,10)=?", (day,))
        targets = [row[0] for row in c.fetchall()]
        conn.close()
        return targets

    def update_graph(self):
        if not os.path.exists(self.db_file):
            return
        day = self.selected_day.get()
        hour = self.selected_hour.get()
        if not day:
            self.ax.clear()
            self.ax.set_title("Bitte wähle einen Tag aus.")
            self.canvas.draw()
            return
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        colors = {'router':'tab:blue', 'cloudflare':'tab:orange', 'google':'tab:green'}
        self.ax.clear()
        targets = self.load_targets(day, hour)
        if hour:
            group_fmt = '%Y-%m-%d %H:%M'
            x_fmt = '%H:%M'
        else:
            group_fmt = '%Y-%m-%d %H'
            x_fmt = '%Hh'
        for target in targets:
            if hour:
                c.execute(f"""
                    SELECT strftime('{group_fmt}', timestamp), AVG(latency_ms)
                    FROM measurements
                    WHERE target=? AND substr(timestamp,1,10)=? AND substr(timestamp,12,2)=?
                    GROUP BY strftime('{group_fmt}', timestamp)
                    ORDER BY strftime('{group_fmt}', timestamp)
                """, (target, day, hour))
            else:
                c.execute(f"""
                    SELECT strftime('{group_fmt}', timestamp), AVG(latency_ms)
                    FROM measurements
                    WHERE target=? AND substr(timestamp,1,10)=?
                    GROUP BY strftime('{group_fmt}', timestamp)
                    ORDER BY strftime('{group_fmt}', timestamp)
                """, (target, day))
            data = c.fetchall()
            if data:
                x = [datetime.datetime.strptime(t, group_fmt.replace('%Y','%Y').replace('%m','%m').replace('%d','%d').replace('%H','%H').replace('%M','%M')) for t, _ in data]
                y = [v for _, v in data]
                self.ax.plot(x, y, label=target, color=colors.get(target, None)) # type: ignore
        self.ax.set_title("Ø Latenz je Ziel")
        self.ax.set_xlabel("Zeit")
        self.ax.set_ylabel("Latenz (ms)")
        self.ax.legend()
        if hour:
            self.ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        else:
            self.ax.xaxis.set_major_formatter(mdates.DateFormatter('%d.%m %Hh'))
        self.fig.autofmt_xdate()
        self.canvas.draw()
        conn.close()

if __name__ == "__main__":
    import sys
    db_file = sys.argv[1] if len(sys.argv) > 1 else "connection_log.db"
    root = tk.Tk()
    root.withdraw()
    GraphWindow(root, db_file=db_file)
    root.mainloop()
