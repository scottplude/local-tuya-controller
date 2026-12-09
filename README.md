# Local Tuya Smart Home Controller

A small, LAN-oriented smart-device dashboard built with Python, TinyTuya, and Flask.

The Tuya IoT platform is used during initial setup to obtain device credentials. Normal on/off commands are sent directly to devices over the local network.

## Features

- Browser-based dashboard for phones, tablets, and computers
- Direct LAN control through TinyTuya
- Multiple devices with per-device protocol versions and datapoints
- Configuration kept outside the Python source code
- Optional sunrise/sunset scheduling
- Windows service deployment using NSSM

## Before running: personalize the examples

The files in this repository are templates, not a ready-to-run configuration. Before starting the application, review and replace the example values that describe your own network, devices, and location.

| Example setting | What to personalize |
|---|---|
| `host` | Usually leave as `0.0.0.0` to listen on the host's network interfaces. Use a specific interface address if you intentionally want to bind only to one. |
| `port` | Change `5000` if that port is already in use. |
| `timezone` | Set the IANA timezone for the location used by the solar scheduler, such as `America/Los_Angeles`. |
| `solar_location.name` and `region` | Replace the example place name with a useful label for your scheduling location. |
| `solar_location.latitude` and `longitude` | Replace the Anaheim example coordinates with the coordinates for the location where you want sunrise/sunset calculated. |
| Each device's `id` | Enter that device's Tuya Device ID. |
| Each device's `ip` | Enter the device's reserved/private LAN IP address. |
| Each device's `key` | Enter that device's TinyTuya Local Key. Keep it secret. |
| `type` | Set to `outlet` or `bulb` as appropriate for the supported device class. |
| `version` | Use the protocol version reported for that device by TinyTuya. |
| `power_dp` | Use the device-specific boolean datapoint that represents power state. |
| `schedule` | Keep or add `sunset_on_sunrise_off` only for devices you want scheduled. |

The sample device names (`Office`, `Garage`), IP addresses, IDs, Local Keys, protocol versions, and datapoints are illustrative placeholders. They are not universal device settings.

The sample solar location is Disneyland in Anaheim, California, used as a public reference point rather than a private residential location. It is only an example. Enter your own desired coordinates and matching timezone if you want the schedule to follow another location.

## Important limitations

- The exact Gosund retail model used in the original project has not been confirmed. Verify that the model works with Smart Life/Tuya and TinyTuya before purchasing multiple units.
- Tuya device protocols and datapoints vary. The example datapoints in `config.example.json` are not universal.
- This example has no login/authentication. Use it only on a trusted LAN, restrict access with the firewall, and do not forward port 5000 from the internet.
- A local device may still need internet access for initial setup, firmware features, or vendor-specific functions. This project only avoids cloud dependency for normal local on/off commands after configuration.
- The built-in Flask server is intended for a small trusted LAN demonstration, not an internet-facing production deployment.

## Quick start

1. Pair a supported device with the Smart Life app.
2. Create a Tuya IoT cloud project and link the Smart Life account.
3. Use TinyTuya's wizard to retrieve each device's ID and Local Key.
4. Find each device's private LAN IP address in the router's DHCP client list.
5. Install Python and dependencies.
6. Copy `config.example.json` to `config.json`.
7. Edit `config.json` and personalize all device, network, and (if used) solar-scheduling values.
8. Start the application.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item config.example.json config.json
notepad config.json
python webapp.py
```

Open `http://127.0.0.1:5000` on the host or `http://WINDOWS-PC-IP:5000` from another device on the LAN.

See [the full setup guide](docs/setup-guide.md) for the complete walkthrough and personalization checklist.

## Repository contents

```text
.
├── webapp.py
├── config.example.json
├── requirements.txt
├── .gitignore
├── README.md
└── docs/
    └── setup-guide.md
```

## Protect your credentials

`config.json` contains Local Keys and must never be committed. It is excluded by `.gitignore`. Do not paste real Local Keys into screenshots, issues, discussions, or public documentation. Also protect Tuya API credentials and TinyTuya output files such as `devices.json` and `tuya-raw.json`.

## License

This repository does not include a license by default. Add a license file only after deciding how you want others to use, modify, and redistribute the project.
