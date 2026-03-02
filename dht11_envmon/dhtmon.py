import time
import sqlite3
import logging
import logging.handlers
import json
import os
import smtplib
import ssl
from email.mime.text import MIMEText
from email.header import Header
from datetime import datetime, timedelta
import socket

# Import common configuration
try:
    from common import get_db_connection, init_db, load_thresholds, LOG_FILE
except ImportError:
    # Fallback if running from a different directory
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from common import get_db_connection, init_db, load_thresholds, LOG_FILE

# --- Configuration ---
# Email Settings (To be configured by user)
ENABLE_EMAIL = False  # Set to True to enable email alerts
SMTP_SERVER = 'smtp.126.com'
SMTP_PORT = 465
EMAIL_SENDER = 'your_email@126.com'
EMAIL_PASSWORD = 'your_password'
EMAIL_RECEIVER = 'admin@example.com'

# Hardware Pin
DHT_PIN = 17  # GPIO2 (BCM)

# --- Logging Setup ---
def setup_logging():
    # LOG_FILE is already resolved in common.py
    log_dir = os.path.dirname(LOG_FILE)
    if not os.path.exists(log_dir):
        try:
            os.makedirs(log_dir)
        except PermissionError:
            # Should already be handled in common.py or install script, but safe fallback
            pass

    logger = logging.getLogger('dhtmon')
    logger.setLevel(logging.INFO)

    # Daily rotation, keep 7 days
    try:
        handler = logging.handlers.TimedRotatingFileHandler(
            LOG_FILE, when='midnight', interval=1, backupCount=7, encoding='utf-8'
        )
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    except Exception as e:
        print(f"Failed to set up file logging: {e}")
    
    # Also log to console for debugging
    console_handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger

logger = setup_logging()

# --- Sensor Reader ---
class SensorReader:
    def __init__(self, pin):
        self.pin = pin
        self.use_mock = False
        try:
            # Try importing Adafruit_DHT (Legacy but common)
            import Adafruit_DHT
            self.sensor = Adafruit_DHT.DHT11
            self.read_func = Adafruit_DHT.read_retry
            self.lib = 'Adafruit_DHT'
        except ImportError:
            try:
                # Try importing gpiozero (Modern)
                from gpiozero import Device
                # Check if running on Pi by checking for pin factory
                if Device.pin_factory is None:
                     raise ImportError("Not running on Pi")
                # Placeholder for gpiozero implementation if needed
                # But for DHT11, Adafruit libraries are more standard.
                # If neither, fall back to mock.
                raise ImportError("No DHT library found")
            except ImportError:
                logger.warning("No DHT library found or not on Pi. Using MOCK sensor.")
                self.use_mock = True

    def read(self):
        if self.use_mock:
            import random
            # Simulate data
            temp = 25.0 + random.uniform(-2, 5)
            hum = 60.0 + random.uniform(-10, 20)
            return hum, temp
        else:
            if self.lib == 'Adafruit_DHT':
                # read_retry attempts up to 15 times
                # We need to implement our own retry logic as per requirements (3 times)
                # But read_retry is blocking and easy. 
                # Requirement: "fail retry 3 times".
                # Let's use read() and manual retry.
                import Adafruit_DHT
                for _ in range(3):
                    humidity, temperature = Adafruit_DHT.read(self.sensor, self.pin)
                    if humidity is not None and temperature is not None:
                        return humidity, temperature
                    time.sleep(2) # Wait a bit before retry
                return None, None
            return None, None

# --- Alert Manager ---
class AlertManager:
    def __init__(self):
        self.last_alert_time = {} # Key: alert_type, Value: timestamp
        self.alert_status = {}    # Key: alert_type, Value: bool (True if currently alerting)
        self.debounce_interval = 1800 # 30 minutes

    def check_and_alert(self, temp, hum, thresholds):
        alerts = []
        
        # Check Temperature
        if temp > thresholds['temperature_max']:
            self._handle_alert('temp', f"Temperature High: {temp:.1f}°C > {thresholds['temperature_max']}°C", temp, hum)
        else:
            self._handle_recovery('temp', f"Temperature Normal: {temp:.1f}°C", temp, hum)

        # Check Humidity
        if hum > thresholds['humidity_max']:
            self._handle_alert('hum', f"Humidity High: {hum:.1f}% > {thresholds['humidity_max']}%", temp, hum)
        else:
            self._handle_recovery('hum', f"Humidity Normal: {hum:.1f}%", temp, hum)

    def _handle_alert(self, alert_type, msg, temp, hum):
        now = time.time()
        should_send = False
        
        if not self.alert_status.get(alert_type, False):
            # New alert
            should_send = True
            self.alert_status[alert_type] = True
            self.last_alert_time[alert_type] = now
        elif now - self.last_alert_time.get(alert_type, 0) > self.debounce_interval:
            # Recurring alert after debounce interval
            should_send = True
            self.last_alert_time[alert_type] = now
            
        if should_send:
            self.send_email(f"[ALERT] {msg}", msg, temp, hum)
            logger.warning(f"ALERT SENT: {msg}")

    def _handle_recovery(self, alert_type, msg, temp, hum):
        if self.alert_status.get(alert_type, False):
            # Recovery from alert
            self.alert_status[alert_type] = False
            self.send_email(f"[RECOVERY] {msg}", msg, temp, hum)
            logger.info(f"RECOVERY SENT: {msg}")

    def send_email(self, subject, body, temp, hum):
        try:
            # Get local IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                # doesn't even have to be reachable
                s.connect(('10.255.255.255', 1))
                IP = s.getsockname()[0]
            except Exception:
                IP = '127.0.0.1'
            finally:
                s.close()

            content = f"""
            Data Center Environment Monitor Alert
            -----------------------------------
            Time: {datetime.now().isoformat()}
            IP: {IP}
            
            Status:
            Temperature: {temp:.1f}°C
            Humidity: {hum:.1f}%
            
            Message:
            {body}
            """
            
            msg = MIMEText(content, 'plain', 'utf-8')
            msg['Subject'] = Header(subject, 'utf-8')
            msg['From'] = EMAIL_SENDER
            msg['To'] = EMAIL_RECEIVER

            if not ENABLE_EMAIL:
                logger.info("Email disabled by configuration. Skipping email send.")
                return

            if EMAIL_SENDER == 'your_email@126.com':
                logger.warning("Email not configured. Skipping email send.")
                return

            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, context=context) as server:
                server.login(EMAIL_SENDER, EMAIL_PASSWORD)
                server.sendmail(EMAIL_SENDER, [EMAIL_RECEIVER], msg.as_string())
                
        except Exception as e:
            logger.error(f"Failed to send email: {e}")

# --- Main Loop ---
def main():
    logger.info("Starting DHT11 Monitor...")
    
    # Initialize DB
    init_db()
    
    sensor = SensorReader(DHT_PIN)
    alert_manager = AlertManager()
    
    while True:
        try:
            # Load thresholds (hot reload support)
            thresholds = load_thresholds()
            
            # Read Sensor
            hum, temp = sensor.read()
            
            status = 'fail'
            if hum is not None and temp is not None:
                status = 'success'
                
                # Check Alerts
                alert_manager.check_and_alert(temp, hum, thresholds)
                
                # Log to DB
                try:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute(
                        "INSERT INTO readings (ts, temp, hum) VALUES (?, ?, ?)",
                        (datetime.now().isoformat(), temp, hum)
                    )
                    conn.commit()
                    conn.close()
                except Exception as e:
                    logger.error(f"Database error: {e}")
            else:
                logger.warning("Failed to read from sensor after retries.")
            
            # Sleep 10 seconds
            time.sleep(10)
            
        except KeyboardInterrupt:
            logger.info("Stopping DHT11 Monitor...")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            time.sleep(10)

if __name__ == "__main__":
    main()
