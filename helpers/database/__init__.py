import psycopg2
from flask import g
from helpers.application import app

DATABASE = "censoescolar.db"

def get_conn():
    conn = getattr(g, '_database', None)
    if conn is None:
        conn = g._database = psycopg2.connect(
            dbname="flaskapp_db",
            user="admin",
            password="admin123",
            host="localhost",
            port="5432"
        )

    return conn

@app.teardown_appcontext
def close_connection(exception):
    conn = getattr(g, '_database', None)
    if conn is not None:
        conn.close()