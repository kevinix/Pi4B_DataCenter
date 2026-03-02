from flask import Flask, render_template, jsonify, request, Response
import sqlite3
import csv
import io
import os
from datetime import datetime

# Import common configuration
try:
    from common import get_db_connection, load_thresholds
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from common import get_db_connection, load_thresholds

app = Flask(__name__)

@app.route('/')
def index():
    thresholds = load_thresholds()
    return render_template('index.html', thresholds=thresholds)

@app.route('/history')
def history():
    return render_template('history.html')

@app.route('/api/current')
def api_current():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM readings ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return jsonify({
            'ts': row['ts'],
            'temp': row['temp'],
            'hum': row['hum']
        })
    else:
        return jsonify({})

@app.route('/api/recent')
def api_recent():
    """Get last 10 readings for the dashboard chart"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM readings ORDER BY id DESC LIMIT 10")
    rows = cursor.fetchall()
    conn.close()
    
    data = []
    for row in reversed(rows): # Reverse to show oldest to newest
        data.append({
            'ts': row['ts'],
            'temp': row['temp'],
            'hum': row['hum']
        })
    return jsonify(data)

@app.route('/api/range')
def api_range():
    start_str = request.args.get('start')
    end_str = request.args.get('end')
    
    if not start_str or not end_str:
        return jsonify({'error': 'Missing start or end parameter'}), 400
        
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM readings WHERE ts BETWEEN ? AND ? ORDER BY ts ASC",
        (start_str, end_str)
    )
    rows = cursor.fetchall()
    conn.close()
    
    data = []
    for row in rows:
        data.append({
            'ts': row['ts'],
            'temp': row['temp'],
            'hum': row['hum']
        })
    return jsonify(data)

@app.route('/api/export_csv')
def export_csv():
    start_str = request.args.get('start')
    end_str = request.args.get('end')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if start_str and end_str:
        cursor.execute(
            "SELECT * FROM readings WHERE ts BETWEEN ? AND ? ORDER BY ts ASC",
            (start_str, end_str)
        )
    else:
        cursor.execute("SELECT * FROM readings ORDER BY ts ASC")
        
    rows = cursor.fetchall()
    conn.close()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Timestamp', 'Temperature(C)', 'Humidity(%)'])
    
    for row in rows:
        writer.writerow([row['id'], row['ts'], row['temp'], row['hum']])
        
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=env_data.csv"}
    )

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
