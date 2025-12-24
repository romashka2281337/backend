#!/usr/bin/env python3
import zmq
import json
import psycopg2
from datetime import datetime

DB_CFG = {
    "host": "localhost",
    "dbname": "gps_db",
    "user": "boss",
    "password": "boss2802",
    "port": 5432
}

def save_measurement(db_conn, payload: dict) -> bool:
    try:
        loc = payload.get("location") or {}
        cells = payload.get("cell_info") or []

        dev_id = payload.get("device_id", "Unknown_Device")
        ts = payload.get("timestamp", int(datetime.now().timestamp() * 1000))

        lat = loc.get("latitude")
        lon = loc.get("longitude")
        alt = loc.get("altitude")
        spd = loc.get("speed")

        rssi = rsrp = rsrq = rssnr = pci = mcc = mnc = None

        for cell in cells:
            if cell.get("type") != "LTE":
                continue

            ident = cell.get("identity") or {}
            sig = cell.get("signal") or {}

            rssi = sig.get("rssi")
            rsrp = sig.get("rsrp")
            rsrq = sig.get("rsrq")
            rssnr = sig.get("rssnr")

            pci = ident.get("pci")
            mcc = ident.get("mcc")
            mnc = ident.get("mnc")
            break

        srv_time = datetime.now()

        with db_conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO device_measurements
                (device_id, latitude, longitude, altitude, speed,
                 timestamp, server_time,
                 rssi, rsrp, rsrq, rssnr, mcc, mnc, pci)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """,
                (
                    dev_id, lat, lon, alt, spd,
                    ts, srv_time,
                    rssi, rsrp, rsrq, rssnr, mcc, mnc, pci
                )
            )

        db_conn.commit()
        return True

    except Exception as err:
        print("DB INSERT ERROR:", err)
        return False


def run_server():
    print("сервер запускается")

    db = psycopg2.connect(**DB_CFG)
    print("Подключение SQL")

    zmq_ctx = zmq.Context()
    rep_socket = zmq_ctx.socket(zmq.REP)
    rep_socket.bind("tcp://0.0.0.0:8080")

    print("Ожидание")

    while True:
        try:
            raw_msg = rep_socket.recv_string()
        except KeyboardInterrupt:
            break

        msg = raw_msg.strip().lower()

        if msg == "exit":
            rep_socket.send_string("bye")
            continue

        if msg == "test":
            rep_socket.send_string("OK")
            continue

        try:
            data = json.loads(raw_msg)
        except Exception:
            rep_socket.send_string("invalid json")
            continue

        data["server_time"] = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        success = save_measurement(db, data)

        rep_socket.send_string("saved" if success else "db_error")

    rep_socket.close()
    zmq_ctx.term()
    db.close()


if __name__ == "__main__":
    run_server()