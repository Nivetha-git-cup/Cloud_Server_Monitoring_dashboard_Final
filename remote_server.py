from flask import Flask, jsonify
import random
from datetime import datetime
import time

app = Flask(__name__)

server_start_time = time.time()


@app.route("/api/remote-stats")
def remote_stats():

    uptime = int(time.time() - server_start_time)

    hours = uptime // 3600
    minutes = (uptime % 3600) // 60
    seconds = uptime % 60

    return jsonify({
        "server_name": "Remote Demo Server",
        "server_type": "Demo Server",
        "cpu": round(random.uniform(20, 85), 2),
        "ram": round(random.uniform(30, 80), 2),
        "disk": round(random.uniform(25, 75), 2),
        "status": "Connected (Demo)",
        "uptime_seconds": uptime,
        "uptime": f"{hours}h {minutes}m {seconds}s",
        "time": datetime.now().strftime("%H:%M:%S")
    })


if __name__ == "__main__":
    app.run(port=5001, debug=True)