"""Lógica del sistema del restaurante.

Acá no hay input() ni print(): cada función recibe datos, hace su trabajo
con la base y devuelve un resultado. Si algo está mal, lanza ErrorRestaurante
con un mensaje para mostrarle al usuario.

Este archivo lo usan tanto el menú de la terminal (menu.py) como, más
adelante, las pantallas web.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

RUTA_DB = Path(__file__).parent / "restaurante.db"

CANTIDAD_MESAS = 23
CATEGORIAS = ["entrada", "principal", "postre", "bebida"]
MEDIOS_PAGO = ["efectivo", "debito", "credito", "transferencia", "mercado pago"]

# Una mesa abierta a las 00:30 todavía es parte del turno noche del día anterior.
# Todo lo que se abre antes de esta hora cuenta para el día anterior.
HORA_CORTE_JORNADA = 6


class ErrorRestaurante(Exception):
    """Error esperable (mesa inexistente, plato que no existe, etc.)."""


# ---------------------------------------------------------------------------
# Base de datos
# ---------------------------------------------------------------------------

@contextmanager
def conectar():
    """Abre la base, guarda los cambios al terminar y siempre la cierra.

    Se usa así:
        with conectar() as conexion:
            conexion.execute(...)
    """
    conexion = sqlite3.connect(RUTA_DB)
    conexion.row_factory = sqlite3.Row  # permite leer columnas por nombre
    conexion.execute("PRAGMA foreign_keys = ON")
    try:
        yield conexion
        conexion.commit()
    finally:
        conexion.close()


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def formatear_precio(precio):
    return "$" + f"{precio:,}".replace(",", ".")


# ---------------------------------------------------------------------------
# Carta
# ---------------------------------------------------------------------------

def agregar_plato(nombre, precio, categoria):
    nombre = nombre.strip()
    categoria = categoria.strip().lower()
    if not nombre:
        raise ErrorRestaurante("El plato tiene que tener un nombre.")
    if precio <= 0:
        raise ErrorRestaurante("El precio tiene que ser mayor a cero.")
    if categoria not in CATEGORIAS:
        raise ErrorRestaurante(f"Categoría inválida: {categoria}.")

    with conectar() as conexion:
        cursor = conexion.execute(
            "INSERT INTO plato (nombre, precio, categoria) VALUES (?, ?, ?)",
            (nombre, precio, categoria),
        )
        return cursor.lastrowid


def listar_platos():
    with conectar() as conexion:
        filas = conexion.execute(
            "SELECT id, nombre, precio, categoria FROM plato ORDER BY categoria, nombre"
        ).fetchall()
    return [dict(fila) for fila in filas]


def cambiar_precio(plato_id, nuevo_precio):
    if nuevo_precio <= 0:
        raise ErrorRestaurante("El precio tiene que ser mayor a cero.")

    with conectar() as conexion:
        cursor = conexion.execute(
            "UPDATE plato SET precio = ? WHERE id = ?", (nuevo_precio, plato_id)
        )
        if cursor.rowcount == 0:
            raise ErrorRestaurante(f"No existe el plato número {plato_id}.")


# ---------------------------------------------------------------------------
# Mesas y comandas
# ---------------------------------------------------------------------------

def validar_mesa(mesa):
    if not 1 <= mesa <= CANTIDAD_MESAS:
        raise ErrorRestaurante(f"La mesa {mesa} no existe (son de 1 a {CANTIDAD_MESAS}).")


def buscar_comanda_abierta(conexion, mesa):
    fila = conexion.execute(
        "SELECT id FROM comanda WHERE mesa = ? AND cierre IS NULL", (mesa,)
    ).fetchone()
    if fila is None:
        return None
    return fila["id"]


def comanda_abierta_o_error(conexion, mesa):
    """Como buscar_comanda_abierta, pero si la mesa está libre lanza un error."""
    validar_mesa(mesa)
    comanda_id = buscar_comanda_abierta(conexion, mesa)
    if comanda_id is None:
        raise ErrorRestaurante(f"La mesa {mesa} no está abierta.")
    return comanda_id


def calcular_total(conexion, comanda_id):
    fila = conexion.execute(
        "SELECT COALESCE(SUM(cantidad * precio_unitario), 0) AS total "
        "FROM item_comanda WHERE comanda_id = ?",
        (comanda_id,),
    ).fetchone()
    return fila["total"]


def abrir_mesa(mesa, comensales, nota=""):
    validar_mesa(mesa)
    if comensales <= 0:
        raise ErrorRestaurante("Tiene que haber al menos un comensal.")

    with conectar() as conexion:
        if buscar_comanda_abierta(conexion, mesa) is not None:
            raise ErrorRestaurante(f"La mesa {mesa} ya está abierta.")
        cursor = conexion.execute(
            "INSERT INTO comanda (mesa, comensales, apertura, nota) VALUES (?, ?, ?, ?)",
            (mesa, comensales, ahora(), nota.strip() or None),
        )
        return cursor.lastrowid


def agregar_item(mesa, plato_id, cantidad):
    """Agrega un plato a la mesa. Si ya estaba pedido, suma la cantidad."""
    if cantidad <= 0:
        raise ErrorRestaurante("La cantidad tiene que ser mayor a cero.")

    with conectar() as conexion:
        comanda_id = comanda_abierta_o_error(conexion, mesa)

        plato = conexion.execute(
            "SELECT nombre, precio FROM plato WHERE id = ?", (plato_id,)
        ).fetchone()
        if plato is None:
            raise ErrorRestaurante(f"No existe el plato número {plato_id}.")

        # Si el mismo plato ya está en la comanda al mismo precio, sumamos la cantidad
        # en vez de crear otra fila: "2 x Milanesa" en lugar de dos líneas de 1.
        existente = conexion.execute(
            "SELECT id FROM item_comanda "
            "WHERE comanda_id = ? AND plato_id = ? AND precio_unitario = ?",
            (comanda_id, plato_id, plato["precio"]),
        ).fetchone()

        if existente is None:
            conexion.execute(
                "INSERT INTO item_comanda (comanda_id, plato_id, cantidad, precio_unitario) "
                "VALUES (?, ?, ?, ?)",
                (comanda_id, plato_id, cantidad, plato["precio"]),
            )
        else:
            conexion.execute(
                "UPDATE item_comanda SET cantidad = cantidad + ? WHERE id = ?",
                (cantidad, existente["id"]),
            )
        return plato["nombre"]


def quitar_item(mesa, item_id):
    """Saca un renglón de la comanda (por si se cargó algo por error)."""
    with conectar() as conexion:
        comanda_id = comanda_abierta_o_error(conexion, mesa)
        cursor = conexion.execute(
            "DELETE FROM item_comanda WHERE id = ? AND comanda_id = ?",
            (item_id, comanda_id),
        )
        if cursor.rowcount == 0:
            raise ErrorRestaurante(f"La mesa {mesa} no tiene el renglón {item_id}.")


def cambiar_comensales(mesa, comensales):
    if comensales <= 0:
        raise ErrorRestaurante("Tiene que haber al menos un comensal.")
    with conectar() as conexion:
        comanda_id = comanda_abierta_o_error(conexion, mesa)
        conexion.execute(
            "UPDATE comanda SET comensales = ? WHERE id = ?", (comensales, comanda_id)
        )


def ver_comanda(mesa):
    """Todo lo que hace falta para mostrar la comanda abierta de una mesa."""
    with conectar() as conexion:
        comanda_id = comanda_abierta_o_error(conexion, mesa)
        comanda = conexion.execute(
            "SELECT comensales, apertura, nota FROM comanda WHERE id = ?", (comanda_id,)
        ).fetchone()
        items = conexion.execute(
            "SELECT i.id, p.nombre, i.cantidad, i.precio_unitario, "
            "i.cantidad * i.precio_unitario AS subtotal "
            "FROM item_comanda i JOIN plato p ON p.id = i.plato_id "
            "WHERE i.comanda_id = ? ORDER BY i.id",
            (comanda_id,),
        ).fetchall()
        total = calcular_total(conexion, comanda_id)

    return {
        "mesa": mesa,
        "comensales": comanda["comensales"],
        "apertura": comanda["apertura"],
        "nota": comanda["nota"],
        "items": [dict(item) for item in items],
        "total": total,
        "por_persona": round(total / comanda["comensales"]),
    }


def cerrar_mesa(mesa, medio_pago):
    """Cierra la mesa con su medio de pago y devuelve el total cobrado."""
    medio_pago = medio_pago.strip().lower()
    if medio_pago not in MEDIOS_PAGO:
        raise ErrorRestaurante(f"Medio de pago inválido: {medio_pago}.")

    with conectar() as conexion:
        comanda_id = comanda_abierta_o_error(conexion, mesa)
        total = calcular_total(conexion, comanda_id)
        if total == 0:
            raise ErrorRestaurante(
                f"La mesa {mesa} no tiene nada cargado. Si se fueron sin consumir, cancelala."
            )
        conexion.execute(
            "UPDATE comanda SET cierre = ?, medio_pago = ? WHERE id = ?",
            (ahora(), medio_pago, comanda_id),
        )
        return total


def cancelar_mesa(mesa):
    """Borra una mesa abierta que no consumió nada (se abrió por error o se fueron)."""
    with conectar() as conexion:
        comanda_id = comanda_abierta_o_error(conexion, mesa)
        if calcular_total(conexion, comanda_id) > 0:
            raise ErrorRestaurante(
                f"La mesa {mesa} tiene consumos cargados: quitalos primero o cerrala."
            )
        conexion.execute("DELETE FROM comanda WHERE id = ?", (comanda_id,))


def estado_salon():
    """Las 23 mesas, con lo que tiene cada una si está ocupada."""
    with conectar() as conexion:
        abiertas = conexion.execute(
            "SELECT c.mesa, c.comensales, c.apertura, "
            "COALESCE(SUM(i.cantidad * i.precio_unitario), 0) AS total "
            "FROM comanda c LEFT JOIN item_comanda i ON i.comanda_id = c.id "
            "WHERE c.cierre IS NULL GROUP BY c.id"
        ).fetchall()

    por_mesa = {fila["mesa"]: fila for fila in abiertas}
    mesas = []
    for numero in range(1, CANTIDAD_MESAS + 1):
        fila = por_mesa.get(numero)
        if fila is None:
            mesas.append({"mesa": numero, "ocupada": False})
        else:
            mesas.append({
                "mesa": numero,
                "ocupada": True,
                "comensales": fila["comensales"],
                "desde": fila["apertura"][-5:],
                "total": fila["total"],
            })
    return mesas


# ---------------------------------------------------------------------------
# Resumen del día
# ---------------------------------------------------------------------------

def jornada_actual():
    """La fecha del turno en curso (a las 01:00 todavía es 'ayer')."""
    momento = datetime.now() - timedelta(hours=HORA_CORTE_JORNADA)
    return momento.strftime("%Y-%m-%d")


def resumen_del_dia(fecha=None):
    """Totales de las mesas cerradas en una jornada (fecha 'AAAA-MM-DD')."""
    fecha = fecha or jornada_actual()
    corte = f"-{HORA_CORTE_JORNADA} hours"

    with conectar() as conexion:
        comandas = conexion.execute(
            "SELECT c.id, c.comensales, c.medio_pago, "
            "COALESCE(SUM(i.cantidad * i.precio_unitario), 0) AS total "
            "FROM comanda c LEFT JOIN item_comanda i ON i.comanda_id = c.id "
            "WHERE c.cierre IS NOT NULL AND date(c.apertura, ?) = ? "
            "GROUP BY c.id",
            (corte, fecha),
        ).fetchall()

        platos = conexion.execute(
            "SELECT p.nombre, SUM(i.cantidad) AS cantidad, "
            "SUM(i.cantidad * i.precio_unitario) AS monto "
            "FROM item_comanda i "
            "JOIN comanda c ON c.id = i.comanda_id "
            "JOIN plato p ON p.id = i.plato_id "
            "WHERE c.cierre IS NOT NULL AND date(c.apertura, ?) = ? "
            "GROUP BY p.id ORDER BY cantidad DESC, monto DESC LIMIT 5",
            (corte, fecha),
        ).fetchall()

    total = sum(c["total"] for c in comandas)
    comensales = sum(c["comensales"] for c in comandas)
    por_medio = {medio: 0 for medio in MEDIOS_PAGO}
    for c in comandas:
        por_medio[c["medio_pago"]] += c["total"]

    return {
        "fecha": fecha,
        "mesas": len(comandas),
        "comensales": comensales,
        "total": total,
        "promedio_por_persona": round(total / comensales) if comensales else 0,
        "por_medio_pago": por_medio,
        "platos_mas_vendidos": [dict(p) for p in platos],
    }


# ---------------------------------------------------------------------------
# Plano del salón, visto desde arriba.
# Cada posición es (columna, fila, ancho, alto) en una grilla de 28 x 30.
# Si cambian la disposición del salón, se corrigen estos números.
# ---------------------------------------------------------------------------

PLANO_COLUMNAS = 28
PLANO_FILAS = 30

PLANO_MESAS = {
    1: (21, 17, 4, 2),
    2: (21, 14, 4, 2),
    3: (21, 11, 4, 2),
    4: (21, 8, 4, 2),
    5: (21, 5, 4, 2),
    6: (18, 2, 4, 2),
    7: (13, 2, 4, 2),
    8: (14, 7, 4, 2),
    9: (14, 10, 4, 2),
    10: (14, 13, 4, 2),
    11: (14, 16, 4, 2),
    12: (12, 19, 4, 2),
    13: (7, 19, 4, 2),
    14: (7, 16, 4, 2),
    15: (7, 13, 4, 2),
    16: (7, 9, 4, 2),
    17: (7, 6, 4, 2),
    18: (7, 2, 4, 2),
    19: (2, 5, 4, 2),
    20: (2, 9, 4, 2),
    21: (2, 13, 4, 2),
    22: (2, 17, 4, 2),
    23: (2, 21, 4, 2),
}

# Lo que no es mesa: (texto, tipo, posición). El tipo define cómo se pinta.
PLANO_REFERENCIAS = [
    ("Entrada", "zona", (4, 1, 2, 3)),
    ("", "columna", (11, 6, 1, 3)),
    ("", "columna", (11, 14, 1, 3)),
    ("Vinoteca", "vinoteca", (20, 23, 6, 1)),
    ("Puerta empleados", "zona", (26, 23, 3, 2)),
    ("Baños", "zona", (1, 26, 6, 5)),
    ("Barra", "barra", (8, 26, 8, 3)),
    ("Cocina", "zona", (21, 26, 3, 4)),
]
