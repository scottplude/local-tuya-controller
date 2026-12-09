import json
import threading
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import tinytuya
from astral import LocationInfo
from astral.sun import sun
from flask import Flask, jsonify, render_template_string, request

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"

if not CONFIG_PATH.exists():
    raise SystemExit(
        "Missing config.json. Copy config.example.json to config.json "
        "and enter your device credentials."
    )

with CONFIG_PATH.open("r", encoding="utf-8") as config_file:
    CONFIG = json.load(config_file)

DEVICES = CONFIG.get("devices", {})
HOST = CONFIG.get("host", "0.0.0.0")
PORT = int(CONFIG.get("port", 5000))

app = Flask(__name__)
device_locks = {name: threading.Lock() for name in DEVICES}


def connect_device(config):
    device_type = config.get("type", "outlet").lower()
    device_class = tinytuya.BulbDevice if device_type == "bulb" else tinytuya.OutletDevice

    device = device_class(
        config["id"],
        config["ip"],
        config["key"]
    )
    device.set_version(float(config.get("version", 3.3)))
    device.set_socketTimeout(5)
    return device


def get_device_status(name):
    config = DEVICES[name]
    if not config.get("ip"):
        return {"name": name, "status": "not_configured"}

    with device_locks[name]:
        try:
            result = connect_device(config).status()
            dps = result.get("dps", {}) if isinstance(result, dict) else {}
            state = dps.get(str(config.get("power_dp", "1")))

            if state is True:
                status = "on"
            elif state is False:
                status = "off"
            else:
                status = "unknown"

            return {"name": name, "status": status}
        except Exception as error:
            app.logger.warning("%s status error: %s", name, error)
            return {"name": name, "status": "offline"}


def set_device_state(name, state):
    if name not in DEVICES:
        return False, "Unknown device"

    config = DEVICES[name]
    if not config.get("ip"):
        return False, "Device IP address is not configured"

    if state not in ("on", "off"):
        return False, "Action must be on or off"

    with device_locks[name]:
        try:
            device = connect_device(config)
            result = device.turn_on() if state == "on" else device.turn_off()
            expected = state == "on"
            power_dp = str(config.get("power_dp", "1"))

            if isinstance(result, dict):
                actual = result.get("dps", {}).get(power_dp)
                if actual is expected:
                    return True, f"{name} turned {state.upper()}"

            # Some devices acknowledge a command without returning the
            # datapoint. Read status once to verify the resulting state.
            verify = device.status()
            actual = verify.get("dps", {}).get(power_dp, None)
            if actual is expected:
                return True, f"{name} turned {state.upper()}"

            return False, "Command sent, but state was not confirmed"
        except Exception as error:
            app.logger.warning("%s control error: %s", name, error)
            return False, "Communication error"

HTML = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Local Smart Home</title>
  <style>
    body { font-family: Arial, sans-serif; background: #f2f2f2; margin: 20px; }
    h1 { text-align: center; }
    .device { background: white; padding: 18px; margin: 14px auto;
              max-width: 480px; border-radius: 10px; }
    button { padding: 13px 24px; margin: 6px; font-size: 16px; }
    .status { font-weight: bold; }
    #message { text-align: center; min-height: 1.4em; }
  </style>
</head>
<body>
  <h1>Local Smart Home</h1>
  <div id="message" role="status"></div>
  <div id="devices"></div>
<script>
async function loadDevices() {
  const response = await fetch("/api/status");
  const devices = await response.json();
  const container = document.getElementById("devices");
  container.replaceChildren();

  for (const device of devices) {
    const card = document.createElement("section");
    card.className = "device";

    const heading = document.createElement("h2");
    heading.textContent = device.name;
    const status = document.createElement("p");
    status.className = "status";
    status.textContent = "Status: " + device.status;

    const on = document.createElement("button");
    on.textContent = "ON";
    on.addEventListener("click", () => control(device.name, "on"));

    const off = document.createElement("button");
    off.textContent = "OFF";
    off.addEventListener("click", () => control(device.name, "off"));

    card.append(heading, status, on, off);
    container.append(card);
  }
}

async function control(name, action) {
  const message = document.getElementById("message");
  message.textContent = "Sending command...";
  try {
    const response = await fetch(
      "/api/control/" + encodeURIComponent(name) + "/" + action,
      { method: "POST" }
    );
    const result = await response.json();
    message.textContent = result.message || "Request completed";
    await loadDevices();
  } catch (error) {
    message.textContent = "Unable to contact the dashboard";
  }
}

loadDevices();
setInterval(loadDevices, 10000);
</script>
</body>
</html>
"""


@app.get("/")
def index():
    return render_template_string(HTML)


@app.get("/api/status")
def all_status():
    return jsonify([get_device_status(name) for name in DEVICES])


@app.get("/api/status/<name>")
def device_status(name):
    if name not in DEVICES:
        return jsonify({"error": "Unknown device"}), 404
    return jsonify(get_device_status(name))


@app.post("/api/control/<name>/<action>")
def device_control(name, action):
    if action not in ("on", "off"):
        return jsonify({"success": False, "message": "Action must be on or off"}), 400

    success, message = set_device_state(name, action)
    return jsonify({"success": success, "message": message}), (200 if success else 502)


def sunrise_sunset_scheduler():
    """Optional scheduler for devices with schedule=sunset_on_sunrise_off."""
    location_config = CONFIG.get("solar_location")
    timezone_name = CONFIG.get("timezone", "America/Los_Angeles")

    if not location_config:
        app.logger.info("No solar_location configured; solar scheduler disabled.")
        return

    location = LocationInfo(
        location_config.get("name", "Home"),
        location_config.get("region", ""),
        timezone_name,
        float(location_config["latitude"]),
        float(location_config["longitude"])
    )
    timezone = ZoneInfo(timezone_name)
    last_states = {}

    app.logger.info("Sunrise/sunset scheduler started.")

    while True:
        now = datetime.now(timezone)
        try:
            solar = sun(location.observer, date=now.date(), tzinfo=timezone)
            sunrise = solar["sunrise"]
            sunset = solar["sunset"]

            for name, config in DEVICES.items():
                if config.get("schedule") != "sunset_on_sunrise_off":
                    continue

                desired = "on" if now >= sunset or now < sunrise else "off"
                if last_states.get(name) != desired:
                    success, message = set_device_state(name, desired)
                    app.logger.info("%s scheduler: %s (success=%s)", name, message, success)
                    if success:
                        last_states[name] = desired

            # One-second polling gives approximately one-second transition
            # resolution, subject to Windows scheduling and network latency.
            time.sleep(1)
        except Exception:
            app.logger.exception("Sunrise/sunset scheduler error")
            time.sleep(30)


if __name__ == "__main__":
    if any(d.get("schedule") == "sunset_on_sunrise_off" for d in DEVICES.values()):
        threading.Thread(target=sunrise_sunset_scheduler, daemon=True).start()

    app.logger.info("Starting local Tuya dashboard on %s:%s", HOST, PORT)
    app.run(host=HOST, port=PORT, debug=False, threaded=True)
