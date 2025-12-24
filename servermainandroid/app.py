from flask import Flask, jsonify, render_template
import psycopg2

app = Flask(__name__)

# база
db_conf = {
    "host": "localhost",
    "dbname": "gps_db",
    "user": "boss",
    "password": "boss2802",
    "port": 5432
}

db = psycopg2.connect(**db_conf)

@app.route("/")
def main():
    return render_template("index.html")

@app.route("/api/track")
def track():
    cur = db.cursor()
    
    # берем данные
    cur.execute("""
        SELECT latitude, longitude, rsrp, server_time, mcc, mnc
        FROM device_measurements
        WHERE latitude IS NOT NULL AND longitude IS NOT NULL
        ORDER BY id
    """)
    
    result = []
    for r in cur.fetchall():
        lat, lon, rsrp, t, mcc, mnc = r
        
        # оператор
        op = ""
        if mcc or mnc:
            op = f"{mcc or ''}-{mnc or ''}"
        
        # точка на карте
        point = {
            "lat": float(lat),
            "lon": float(lon),
            "rsrp": int(rsrp) if rsrp else None,
            "time": t.isoformat() if t else "",
            "operator": op
        }
        result.append(point)
    
    cur.close()
    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True)