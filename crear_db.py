import sqlite3

conexion = sqlite3.connect("restaurante.db")
cursor = conexion.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS plato (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    precio INTEGER NOT NULL,
    categoria TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS comanda (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mesa INTEGER NOT NULL,
    comensales INTEGER NOT NULL,
    apertura TEXT NOT NULL,
    cierre TEXT,
    medio_pago TEXT,
    nota TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS item_comanda (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    comanda_id INTEGER NOT NULL REFERENCES comanda(id),
    plato_id INTEGER NOT NULL REFERENCES plato(id),
    cantidad INTEGER NOT NULL,
    precio_unitario INTEGER NOT NULL
)
""")

conexion.commit()
conexion.close()
print("Base de datos creada")