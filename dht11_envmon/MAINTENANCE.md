# Maintenance Manual

## 1. Service Management

The system runs as two systemd services:
*   `dhtmon.service`: Backend data collection and alerting.
*   `dhtmon-web.service`: Web interface.

**Check Status:**
```bash
sudo systemctl status dhtmon
sudo systemctl status dhtmon-web
```

**Restart Services:**
```bash
sudo systemctl restart dhtmon
sudo systemctl restart dhtmon-web
```

**Stop Services:**
```bash
sudo systemctl stop dhtmon
sudo systemctl stop dhtmon-web
```

## 2. Database Maintenance

The data is stored in a SQLite database at `/home/pi/dht11_envmon/env.db`.

### Backup
To backup the database, simply copy the file:
```bash
cp /home/pi/dht11_envmon/env.db /home/pi/dht11_envmon/env.db.backup_$(date +%F)
```
*Recommendation: Set up a cron job to back up daily.*

### Restore
1.  Stop the services:
    ```bash
    sudo systemctl stop dhtmon dhtmon-web
    ```
2.  Restore the file:
    ```bash
    cp /path/to/backup/env.db /home/pi/dht11_envmon/env.db
    ```
3.  Start services:
    ```bash
    sudo systemctl start dhtmon dhtmon-web
    ```

### Data Cleanup (Vacuum)
If the database becomes too large, you can clean up old data (e.g., older than 30 days):
```bash
sqlite3 /home/pi/dht11_envmon/env.db "DELETE FROM readings WHERE ts < date('now', '-30 days'); VACUUM;"
```

## 3. Threshold Configuration

The thresholds are stored in `/etc/dhtmon/threshold.json`.

**Modify Thresholds:**
1.  Edit the file:
    ```bash
    sudo nano /etc/dhtmon/threshold.json
    ```
2.  Update values:
    ```json
    {
        "temperature_max": 28.0,
        "humidity_max": 70.0
    }
    ```
3.  **Save and Exit.** The `dhtmon.py` service reloads this file automatically every loop (every 10s), so **no restart is required** for threshold changes.

## 4. System Upgrade

To upgrade the software (e.g., new python code):

1.  **Backup DB and Config**:
    ```bash
    cp /home/pi/dht11_envmon/env.db ~/env.db.bak
    cp /etc/dhtmon/threshold.json ~/threshold.json.bak
    ```

2.  **Update Code**:
    Pull the latest code from git or copy new files to `/home/pi/dht11_envmon/`.

3.  **Update Dependencies**:
    ```bash
    pip3 install -r /home/pi/dht11_envmon/requirements.txt
    ```

4.  **Restart Services**:
    ```bash
    sudo systemctl restart dhtmon dhtmon-web
    ```

5.  **Verify**:
    Check logs at `/var/log/dhtmon/alert.log` to ensure no errors occur.
