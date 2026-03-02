# Data Center Environment Monitor (DHT11 + Pi4B)

Based on Raspberry Pi 4B and DHT11 sensor, this system monitors temperature and humidity in a data center environment. It provides real-time web visualization, historical data analysis, and email alerts for abnormal conditions.

## Features

*   **Real-time Monitoring**: Reads temperature and humidity every 10 seconds.
*   **Web Dashboard**: Visualizes current status and recent trends via a responsive Web UI.
*   **Historical Analysis**: Query historical data by date range and export to CSV.
*   **Alerting System**: Sends email alerts via SMTP (SSL) when thresholds are exceeded (with debounce logic).
*   **Robustness**: Automatic retries on sensor failure, systemd service for auto-start, and log rotation.

## Hardware Requirements

*   Raspberry Pi 4B
*   DHT11 Temperature & Humidity Sensor
*   10kΩ Pull-up Resistor
*   Jumper wires

### Wiring Guide

| DHT11 Pin | Raspberry Pi Pin | Note |
| :--- | :--- | :--- |
| VCC | 3.3V (Pin 1 or 17) | |
| DATA | GPIO 2 (Pin 3) | Connect 10kΩ resistor between VCC and DATA |
| GND | GND (Pin 6 or 9) | |

## Installation

1.  **Clone the repository** (or copy files) to your Raspberry Pi.

2.  **Run the installation script** with root privileges:

    ```bash
    cd dht11_envmon
    sudo chmod +x install.sh
    sudo ./install.sh
    ```

    This script will:
    *   Install system dependencies (`python3-pip`, `sqlite3`, etc.).
    *   Setup the directory structure at `/home/pi/dht11_envmon`.
    *   Install Python requirements.
    *   Configure systemd services (`dhtmon.service`, `dhtmon-web.service`).
    *   Start the services.

## Configuration

### 1. Threshold Configuration

Edit `/etc/dhtmon/threshold.json` to change alarm thresholds (supports hot-reloading):

```json
{
    "temperature_max": 28.0,
    "humidity_max": 70.0
}
```

### 2. Email Alert Configuration

Edit `/home/pi/dht11_envmon/dhtmon.py` to configure your SMTP settings:

```python
SMTP_SERVER = 'smtp.126.com'
SMTP_PORT = 465
EMAIL_SENDER = 'your_email@126.com'
EMAIL_PASSWORD = 'your_password'
EMAIL_RECEIVER = 'admin@example.com'
```

*Note: You need to restart the service after changing email settings.*
```bash
sudo systemctl restart dhtmon.service
```

## Usage

### Web Interface

Access the dashboard via your browser: `http://<Pi_IP>:8080` (e.g., `http://192.168.9.178:8080`).

*   **Dashboard**: Shows real-time temperature/humidity and status.
*   **History**: Click "History" in the nav bar to query past data and export CSV.

### Logs

*   **Alert Logs**: `/var/log/dhtmon/alert.log`
*   **Service Status**:
    ```bash
    systemctl status dhtmon.service
    systemctl status dhtmon-web.service
    ```

## Development

*   **Project Structure**:
    *   `dhtmon.py`: Main data collection and alerting daemon.
    *   `webapp.py`: Flask web server.
    *   `common.py`: Shared database and config logic.
    *   `templates/`: HTML templates.
    *   `static/`: Static assets (if any).

*   **Mock Mode**: If no DHT library is found (e.g., dev environment), the system automatically falls back to Mock mode, generating random data.

