
import csv
import sys
import time
import sqlite3
import socket
import datetime
from pythonping import ping
import psutil
import subprocess
import os


# Bestimme das App-Verzeichnis wie in network_util_gui.py
if getattr(sys, 'frozen', False):
    # Running as PyInstaller exe
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(APP_DIR, "connection_log.db")

INTERVAL = 10          # seconds between measurements
PING_COUNT = 10        # pings per target

TARGETS = {
    "router": None,        # filled dynamically
    "cloudflare": "1.1.1.1",
    "google": "8.8.8.8"
}
# -----------------------------
# Database Viewer/Exporter
# -----------------------------

class DatabaseViewer:
    def __init__(self, db_file=DB_FILE):
        self.db_file = db_file

    def fetch_all(self):
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        c.execute("SELECT * FROM measurements")
        rows = c.fetchall()
        conn.close()
        return rows

    def display(self):
        rows = self.fetch_all()
        if not rows:
            print("No data found.")
            return
        print(f"{'Timestamp':<25} {'Target':<12} {'Latency(ms)':<12} {'Jitter(ms)':<12} {'Loss(%)':<8}")
        print("-"*75)
        for row in rows:
            print(f"{row[0]:<25} {row[1]:<12} {row[2]:<12.2f} {row[3]:<12.2f} {row[4]:<8.2f}")

    def export_csv(self, filename):
        rows = self.fetch_all()
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "target", "latency_ms", "jitter_ms", "packet_loss"])
            writer.writerows(rows)
        print(f"Exported {len(rows)} rows to {filename}")



class ConnectionTool:
    def __init__(self, db_file=DB_FILE):
        self.db_file = db_file

    def get_default_gateway(self):
        result = subprocess.check_output("ipconfig", shell=True).decode(errors="ignore")
        gateway_labels = ["Default Gateway", "Standardgateway"]
        for line in result.splitlines():
            for label in gateway_labels:
                if label in line:
                    gw = line.split(":")[-1].strip()
                    # Only return if it's a valid IPv4 address
                    if gw and any(c.isdigit() for c in gw) and "." in gw:
                        return gw
        return None

    def measure_target(self,target):
        try:
            responses = ping(target, count=PING_COUNT, timeout=1)
            times = [r.time_elapsed_ms for r in responses if r.success]

            packet_loss = responses.packet_loss * 100
            avg_latency = sum(times)/len(times) if times else None
            jitter = (max(times) - min(times)) if len(times) > 1 else 0

            return avg_latency, jitter, packet_loss
        except Exception:
            return None, None, 100

    # -----------------------------
    # Database
    # -----------------------------


    def init_db(self):
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        # Store timestamp as ISO 8601 string (TEXT)
        c.execute("""
            CREATE TABLE IF NOT EXISTS measurements (
                timestamp TEXT,  -- ISO 8601 string
                target TEXT,
                latency_ms REAL,
                jitter_ms REAL,
                packet_loss REAL
            )
        """)
        conn.commit()
        conn.close()

    def insert_row(self, ts, target, latency, jitter, loss):
        # Ensure timestamp is stored as ISO string
        if hasattr(ts, 'isoformat'):
            ts = ts.isoformat()
        conn = sqlite3.connect(self.db_file)
        c = conn.cursor()
        c.execute(
            "INSERT INTO measurements VALUES (?,?,?,?,?)",
            (ts, target, latency, jitter, loss)
        )
        conn.commit()
        conn.close()

    # -----------------------------
    # Main Loop
    # -----------------------------

    def run(self, stop_event=None):
        TARGETS["router"] = self.get_default_gateway()
        if not TARGETS["router"]:
            raise RuntimeError("Could not determine router IP")

        print("Monitoring targets:")
        for k, v in TARGETS.items():
            print(f"  {k}: {v}")

        self.init_db()

        while True:
            if stop_event is not None and stop_event.is_set():
                print("Messung gestoppt.")
                break
            ts = datetime.datetime.now(datetime.UTC)

            for name, target in TARGETS.items():
                latency, jitter, loss = self.measure_target(target)
                self.insert_row(ts, name, latency, jitter, loss)

            # Wartezeit ggf. vorzeitig abbrechbar machen
            if stop_event is not None:
                for _ in range(INTERVAL):
                    if stop_event.is_set():
                        break
                    time.sleep(1)
            else:
                time.sleep(INTERVAL)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "view":
            DatabaseViewer().display()
        elif sys.argv[1] == "export":
            if len(sys.argv) > 2:
                DatabaseViewer().export_csv(sys.argv[2])
            else:
                print("Usage: python connection_tool.py export <filename.csv>")
        else:
            print("Unknown command. Use 'view' or 'export <filename.csv>'")
    else:
        ConnectionTool().run()
