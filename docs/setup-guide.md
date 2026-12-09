# Complete setup guide

This guide describes a Windows-hosted, local-network Tuya controller. Menu names in Smart Life and the Tuya IoT portal can change; use the current on-screen wording if it differs.

## 1. Hardware selection

Choose a Gosund/Tuya-compatible Wi-Fi outlet or bulb that can be paired with the Smart Life or Tuya Smart app and that TinyTuya supports locally. It should support 2.4 GHz Wi-Fi.

**Model qualification:** The exact retail model number from the original installation has not been confirmed. Do not assume every Gosund-branded product has the same chipset, firmware, protocol, or datapoints. Test one unit before buying several.

## 2. Pair the device in Smart Life

1. Install Smart Life on iOS or Android.
2. Connect the phone to the home's 2.4 GHz Wi-Fi.
3. Plug in the device and put it into pairing mode, following its manual.
4. In Smart Life, select Add Device and choose the appropriate device category.
5. If the app offers Bluetooth-assisted discovery, allow Bluetooth and follow the prompts.
6. Complete Wi-Fi provisioning and verify that the app can turn the device on and off.
7. Give each device a recognizable name.

Bluetooth-assisted setup is model-dependent. Bluetooth is not used by this project for ongoing control; TinyTuya communicates with the device over Wi-Fi.

## 3. Create a Tuya IoT project

1. Visit https://iot.tuya.com/ and create a developer account.
2. Create a Cloud Development project using the Smart Home development method.
3. Choose the data center that matches the Smart Life account region.
4. In the project, locate the API services/authorizations and enable the services required by the current TinyTuya wizard. Tuya's service names and subscription process can change.
5. Open the project's device linking area and choose to link a Tuya app account.
6. Display the QR code, open Smart Life, use its scanner, and authorize the link.
7. Return to the Tuya portal and confirm that the paired device appears in the project's device list.

If devices do not appear, verify the Smart Life account region and Tuya project data center.

## 4. Retrieve Device IDs and Local Keys with TinyTuya

Install Python from https://www.python.org/downloads/windows/. During installation, enable the option to add Python to PATH.

Open PowerShell:

```powershell
python --version
python -m pip install --upgrade pip
python -m pip install tinytuya
python -m tinytuya wizard
```

Follow the wizard prompts for the Tuya Access ID, Access Secret, region, and device information. The Access ID and Secret are in the Tuya project details. The wizard uses the Tuya cloud project to retrieve the devices and Local Keys.

TinyTuya may create files such as `devices.json` and `tuya-raw.json`. Treat these as credential files. Never publish them.

## 5. Discover the LAN IP address

First try TinyTuya's scanner:

```powershell
python -m tinytuya scan
```

You can also find the device in a typical consumer router:

1. Sign in to the router's administration page.
2. Find Connected Devices, DHCP Clients, Attached Devices, LAN Devices, or Network Map.
3. Identify the device by its name or MAC address.
4. Record its private LAN IP address.
5. If supported, create a DHCP reservation so that the device keeps the same address.

Use the private LAN address (for example, `192.168.1.148`), not a public IP address shown by an app. The Windows host and device must be able to communicate on the same LAN.

## 6. Install this repository

Install Git for Windows from https://git-scm.com/download/win.

Clone the repository:

```powershell
git clone https://github.com/YOUR-USERNAME/local-tuya-controller.git
cd local-tuya-controller
```

Replace `YOUR-USERNAME` with your GitHub username. Alternatively, download the repository ZIP from GitHub and extract it.

Create and activate a virtual environment:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks virtual-environment activation, use Command Prompt or follow Microsoft's current PowerShell execution-policy documentation. Do not weaken system policy unnecessarily.

## 7. Personalize the configuration

Copy the example configuration:

```powershell
Copy-Item config.example.json config.json
notepad config.json
```

**Do not edit `config.example.json` with your real credentials.** Edit `config.json`; it is excluded from Git by `.gitignore`.

### Values that must be personalized

| JSON setting | Required action |
|---|---|
| `host` | The example uses `0.0.0.0` to listen on network interfaces. Keep it if you want LAN clients to connect; otherwise bind to a specific host interface address. |
| `port` | The example uses `5000`. Change it if another application already uses that port, and update firewall rules and URLs accordingly. |
| `timezone` | Set the IANA timezone for the solar-scheduling location. Example: `America/Los_Angeles`. |
| `solar_location.name` / `region` | Replace the example place label with a descriptive name and region. |
| `solar_location.latitude` / `longitude` | Replace the Anaheim sample coordinates with the coordinates for the location whose sunrise/sunset you want to use. |
| `devices` names | Rename `Office` and `Garage` to match your own devices. These names appear on the dashboard. |
| `id` | Replace each placeholder with the correct Tuya Device ID. |
| `ip` | Replace each sample address with the device's reserved/private LAN IP address. |
| `key` | Replace each placeholder with that device's Local Key. Never publish this value. |
| `type` | Use `outlet` or `bulb` according to the device class supported by this application. |
| `version` | Use the protocol version reported by TinyTuya for that specific device. |
| `power_dp` | Use the boolean datapoint representing power state for that specific device. |
| `schedule` | Keep `sunset_on_sunrise_off` only on devices that should turn on at sunset and off at sunrise. Remove the property from devices that should not be scheduled. |

The example configuration uses Disneyland in Anaheim, California, as a public reference location (latitude `33.8121`, longitude `-117.9190`). These coordinates are deliberately generic and are not intended to represent the user's home. They are not suitable for accurate scheduling elsewhere; replace them with your desired location's coordinates and matching timezone.

The sample device names, IP addresses, IDs, Local Keys, protocol versions, and datapoints are examples only. Do not assume they match your hardware or network.

### Understanding the power datapoint

The power datapoint is device-specific. It is often `1` on outlets, but some bulbs and other products use a different value. Inspect the device's TinyTuya status response and identify the boolean datapoint that changes when the device is switched on/off.

Example status response:

```python
{'dps': {'20': False, '21': 'white', '22': 540}}
```

In that example, datapoint `20` is the power state. Do not copy datapoint `20` to another device unless its own status response confirms it.

## 8. Run and test the Flask application

```powershell
python webapp.py
```

Open `http://127.0.0.1:5000` on the Windows computer. From another LAN device, use `http://WINDOWS-PC-IP:5000`.

If the phone cannot connect, check the Windows firewall and confirm that the host and phone are on the same network.

To create a LAN-only firewall rule for a `192.168.1.0/24` network, run PowerShell as Administrator:

```powershell
New-NetFirewallRule `
  -DisplayName "Local Tuya Flask Dashboard" `
  -Direction Inbound `
  -Protocol TCP `
  -LocalPort 5000 `
  -RemoteAddress 192.168.1.0/24 `
  -Action Allow
```

**Personalize the firewall rule:** Replace `192.168.1.0/24` with your actual trusted LAN subnet. If you change the application's port, change `-LocalPort` as well.

## 9. Install NSSM and run as a Windows service

Download NSSM from https://nssm.cc/download. Extract the 64-bit executable to a permanent location, for example:

```text
C:\Tools\nssm\win64\nssm.exe
```

Do not move the executable after registering the service. Open an elevated PowerShell window.

Find the Python executable:

```powershell
where.exe python
```

Use the exact path returned by that command. If using the virtual environment created above, the Python executable is:

```text
C:\path\to\local-tuya-controller\.venv\Scripts\python.exe
```

Install the service (replace all example paths with the actual paths on your computer):

```powershell
C:\Tools\nssm\win64\nssm.exe install TuyaDashboard "C:\path\to\local-tuya-controller\.venv\Scripts\python.exe" "C:\path\to\local-tuya-controller\webapp.py"
```

Set the working directory:

```powershell
C:\Tools\nssm\win64\nssm.exe set TuyaDashboard AppDirectory "C:\path\to\local-tuya-controller"
C:\Tools\nssm\win64\nssm.exe set TuyaDashboard Start SERVICE_AUTO_START
C:\Tools\nssm\win64\nssm.exe set TuyaDashboard AppExit Default Restart
```

Configure logs:

```powershell
New-Item -ItemType Directory -Force "C:\path\to\local-tuya-controller\logs"

C:\Tools\nssm\win64\nssm.exe set TuyaDashboard AppStdout "C:\path\to\local-tuya-controller\logs\service.log"
C:\Tools\nssm\win64\nssm.exe set TuyaDashboard AppStderr "C:\path\to\local-tuya-controller\logs\error.log"
C:\Tools\nssm\win64\nssm.exe set TuyaDashboard AppRotateFiles 1
C:\Tools\nssm\win64\nssm.exe set TuyaDashboard AppRotateOnline 1
C:\Tools\nssm\win64\nssm.exe set TuyaDashboard AppRotateBytes 1048576
```

Start and verify:

```powershell
C:\Tools\nssm\win64\nssm.exe start TuyaDashboard
Get-Service TuyaDashboard
```

The service should show `Running`. It is configured to start automatically with Windows.

Service commands:

```powershell
C:\Tools\nssm\win64\nssm.exe stop TuyaDashboard
C:\Tools\nssm\win64\nssm.exe start TuyaDashboard
C:\Tools\nssm\win64\nssm.exe restart TuyaDashboard
C:\Tools\nssm\win64\nssm.exe status TuyaDashboard
```

## 10. Optional sunrise/sunset scheduling

Add this property to a device that should follow the solar schedule:

```json
"schedule": "sunset_on_sunrise_off"
```

The application calculates sunrise and sunset locally using Astral and the `solar_location` coordinates and `timezone` in `config.json`. It turns the scheduled device on at/after sunset and off at/after sunrise. The scheduler checks once per second, so actual switching can be delayed by Windows scheduling and device/network response time. It is not a millisecond-precision timer.

The Windows system clock must be accurate. Astronomical calculations are local, but an incorrect system clock will shift the schedule. If the computer is offline for extended periods, arrange a reliable local time source or periodically synchronize its clock.

## 11. Security and troubleshooting

- The dashboard has no authentication. Anyone who can reach it can control the configured devices.
- Restrict the application port to the trusted LAN. Do not configure router port forwarding for it.
- For remote access, use a VPN into the home network rather than exposing Flask directly.
- Protect `config.json`, Tuya API credentials, and TinyTuya output files.
- Reserve device IP addresses in the router.
- If a device is offline, verify its IP, Wi-Fi connection, Local Key, protocol version, and firewall/network isolation settings.
- If commands are sent but status is wrong, verify the power datapoint for that specific device.
- Re-pairing or resetting a device can change its Local Key. Re-run the TinyTuya wizard if needed.
- Some routers isolate wireless clients or separate IoT devices into a VLAN. Ensure the Windows host is allowed to reach the device.
