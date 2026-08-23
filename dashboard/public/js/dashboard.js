(function () {
  "use strict";

  const fields = {
    status: document.getElementById("status"),
    hostname: document.getElementById("hostname"),
    platform: document.getElementById("platform"),
    pid: document.getElementById("pid"),
    load: document.getElementById("load"),
    timestamp: document.getElementById("timestamp"),
    raw: document.getElementById("raw"),
    connection: document.getElementById("connection"),
    dot: document.getElementById("status-dot"),
  };

  async function refreshMetrics() {
    fields.connection.textContent = "Requesting /api/status...";
    try {
      const response = await fetch("/api/status", { cache: "no-store" });
      if (!response.ok) {
        throw new Error("HTTP " + response.status);
      }
      const data = await response.json();
      fields.status.textContent = data.status || "unknown";
      fields.hostname.textContent = data.hostname || "—";
      fields.platform.textContent = data.platform || "—";
      fields.pid.textContent = data.process_id != null ? data.process_id : "—";
      fields.load.textContent = data.load_average
        ? data.load_average["1m"]
        : "—";
      fields.timestamp.textContent = data.timestamp_utc || "—";
      fields.raw.textContent = JSON.stringify(data, null, 2);
      fields.connection.textContent = "Collector reachable";
      fields.dot.className = "dot ok";
    } catch (error) {
      fields.status.textContent = "unavailable";
      fields.raw.textContent = String(error);
      fields.connection.textContent = "Collector unavailable";
      fields.dot.className = "dot error";
    }
  }

  const refreshButton = document.getElementById("refresh");
  if (refreshButton) {
    refreshButton.addEventListener("click", refreshMetrics);
  }

  refreshMetrics();
  setInterval(refreshMetrics, 15000);
})();
