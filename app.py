from flask import Flask, render_template, jsonify
import psutil
import sqlite3
from datetime import datetime
from urllib.request import urlopen
from urllib.error import URLError
import json
import time
import os

app = Flask(__name__)

DATABASE = "monitoring.db"


def create_database():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS monitoring_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            time TEXT,
            cpu REAL,
            ram REAL,
            disk REAL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS remote_monitoring_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cpu REAL,
            ram REAL,
            disk REAL,
            status TEXT,
            time TEXT
        )
    """)

    conn.commit()
    conn.close()


create_database()


@app.route("/")
def dashboard():
    return render_template("index.html")


@app.route("/api/stats")
def stats():
    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory().percent
    disk = psutil.disk_usage(os.path.abspath(os.sep)).percent

    current_time = datetime.now().strftime("%H:%M:%S")

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO monitoring_history (time, cpu, ram, disk)
        VALUES (?, ?, ?, ?)
    """, (current_time, cpu, ram, disk))

    conn.commit()
    conn.close()

    return jsonify({
        "cpu": cpu,
        "ram": ram,
        "disk": disk,
        "status": "Online",
        "time": current_time
    })


@app.route("/api/history")
def history():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT time, cpu, ram, disk
        FROM monitoring_history
        ORDER BY id DESC
        LIMIT 10
    """)

    rows = cursor.fetchall()
    conn.close()

    return jsonify([
        {
            "time": row[0],
            "cpu": row[1],
            "ram": row[2],
            "disk": row[3]
        }
        for row in rows
    ])


@app.route("/api/remote-stats")
def get_remote_stats():
    start_time = time.perf_counter()

    remote_url = os.environ.get(
        "REMOTE_SERVER_URL",
        "http://127.0.0.1:5001"
    ).rstrip("/")

    try:
        with urlopen(
            f"{remote_url}/api/remote-stats",
            timeout=15
        ) as response:
            data = json.loads(response.read().decode("utf-8"))

        response_time = round(
            (time.perf_counter() - start_time) * 1000, 2
        )

        data["response_time_ms"] = response_time

        if response_time < 100:
            data["connection_quality"] = "Excellent"
        elif response_time < 300:
            data["connection_quality"] = "Good"
        else:
            data["connection_quality"] = "Slow"

        data["availability"] = "Available"

        return jsonify(data)

    except (URLError, TimeoutError, ValueError):
        return jsonify({
            "server_name": "Remote Demo Server",
            "status": "Disconnected",
            "cpu": None,
            "ram": None,
            "disk": None,
            "response_time_ms": None,
            "connection_quality": "Unavailable",
            "availability": "Unavailable",
            "time": "--"
        })


@app.route("/api/remote-history")
def remote_history():
    remote_url = os.environ.get(
        "REMOTE_SERVER_URL",
        "http://127.0.0.1:5001"
    ).rstrip("/")

    try:
        with urlopen(
            f"{remote_url}/api/remote-stats",
            timeout=15
        ) as response:
            data = json.loads(response.read().decode("utf-8"))

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO remote_monitoring_history
            (cpu, ram, disk, status, time)
            VALUES (?, ?, ?, ?, ?)
        """, (
            data["cpu"],
            data["ram"],
            data["disk"],
            data["status"],
            data["time"]
        ))

        conn.commit()

        cursor.execute("""
            SELECT * FROM remote_monitoring_history
            ORDER BY id DESC LIMIT 10
        """)

        rows = cursor.fetchall()
        conn.close()

        return jsonify({
            "message": "Remote history saved successfully",
            "history": rows
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(port=5000, debug=True)