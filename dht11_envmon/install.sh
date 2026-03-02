#!/bin/bash

# Check if running as root
if [ "$EUID" -ne 0 ]; then
  echo "Please run as root"
  exit 1
fi

echo "Installing DHT11 Environment Monitor..."

# 1. Install System Dependencies
echo "Installing system dependencies..."
apt-get update
apt-get install -y python3-pip python3-dev python3-venv sqlite3 libgpiod2

# 2. Setup Directory Structure
TARGET_DIR="/home/pi/dht11_envmon"
LOG_DIR="/var/log/dhtmon"
CONFIG_DIR="/etc/dhtmon"

echo "Creating directories..."
mkdir -p $TARGET_DIR
mkdir -p $LOG_DIR
mkdir -p $CONFIG_DIR

# 3. Copy Files
echo "Copying files..."
# Assuming we are running this script from the source directory
cp -r * $TARGET_DIR/
chown -R pi:pi $TARGET_DIR

# 4. Install Python Requirements
echo "Installing Python requirements..."
pip3 install -r $TARGET_DIR/requirements.txt

# 5. Setup Configuration
echo "Setting up configuration..."
if [ ! -f "$CONFIG_DIR/threshold.json" ]; then
    cp $TARGET_DIR/threshold.json $CONFIG_DIR/
fi
# Ensure pi user can read config
chown -R pi:pi $CONFIG_DIR

# 6. Setup Logging Permissions
chown -R pi:pi $LOG_DIR
chmod 755 $LOG_DIR

# 7. Setup Systemd Services
echo "Setting up systemd services..."
cp $TARGET_DIR/dhtmon.service /etc/systemd/system/
cp $TARGET_DIR/dhtmon-web.service /etc/systemd/system/

systemctl daemon-reload
systemctl enable dhtmon.service
systemctl enable dhtmon-web.service

# 8. Start Services
echo "Starting services..."
systemctl start dhtmon.service
systemctl start dhtmon-web.service

echo "Installation Complete!"
echo "Please edit /etc/dhtmon/threshold.json for threshold settings."
echo "Please edit /home/pi/dht11_envmon/dhtmon.py to configure email settings."
echo "Web dashboard available at http://$(hostname -I | awk '{print $1}'):8080"
