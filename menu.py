"""Menú de la terminal: pide datos, llama a logica.py y muestra los resultados."""

import logica
from logica import ErrorRestaurante, formatear_precio


# ---------------------------------------------------------------------------
# Ayudas para pedir datos
# ---------------------------------------------------------------------------

def pedir_entero(mensaje):
    texto = input(mensaje).strip()
    try:
        return int(texto)
    except ValueError:
        raise ErrorRestaurante(f"'{texto}' no es un número válido.")


def elegir_de_lista(titulo, opciones):
    """Muestra las opciones numeradas y devuelve la elegida."""
    print(titulo)
    for numero, opcion in enumerate(opciones, start=1):
        print(f"  {numero}. {opcion}")
    eleccion = pedir_entero("Elegí un número: ")
    if not 1 <= eleccion <= len(opciones):
        raise ErrorRestaurante("Esa opción no existe.")
    return opciones[eleccion - 1]


# ---------------------------------------------------------------------------
# Carta
# ---------------------------------------------------------------------------

def mostrar_platos():
    platos = logica.listar_platos()
    if not platos:
        print("Todavía no hay platos cargados.")
        return
    for plato in platos:
        print(f"{plato['id']}. {plato['nombre']} - "
              f"{formatear_precio(plato['precio'])} ({plato['categoria']})")


def opcion_agregar_plato():
    nombre = input("Nombre del plato: ")
    precio = pedir_entero("Precio (sin puntos ni $): ")
    categoria = elegir_de_lista("Categoría:", logica.CATEGORIAS)
    logica.agregar_plato(nombre, precio, categoria)
    print(f"Plato '{nombre.strip()}' guardado.")


def opcion_cambiar_precio():
    mostrar_platos()
    plato_id = pedir_entero("Número de plato: ")
    nuevo_precio = pedir_entero("Nuevo precio: ")
    logica.cambiar_precio(plato_id, nuevo_precio)
    print(f"Precio actualizado a {formatear_precio(nuevo_precio)}.")


# ---------------------------------------------------------------------------
# Mesas
# ---------------------------------------------------------------------------

def opcion_ver_salon():
    mesas = logica.estado_salon()
    ocupadas = [m for m in mesas if m["ocupada"]]
    if not ocupadas:
        print("Todas las mesas están libres.")
        return
    for m in ocupadas:
        print(f"Mesa {m['mesa']:>2}: {m['comensales']} comensales, "
              f"desde {m['desde']}, lleva {formatear_precio(m['total'])}")
    comensales = sum(m["comensales"] for m in ocupadas)
    print(f"\n{len(ocupadas)} de {logica.CANTIDAD_MESAS} mesas ocupadas, "
          f"{comensales} comensales.")


def opcion_abrir_mesa():
    mesa = pedir_entero(f"Número de mesa (1-{logica.CANTIDAD_MESAS}): ")
    comensales = pedir_entero("Cantidad de comensales: ")
    nota = input("Nota (opcional, Enter para saltear): ")
    logica.abrir_mesa(mesa, comensales, nota)
    print(f"Mesa {mesa} abierta con {comensales} comensales.")


def opcion_agregar_a_mesa():
    mesa = pedir_entero("Número de mesa: ")
    logica.ver_comanda(mesa)  # si la mesa no está abierta, corta acá con el error
    mostrar_platos()
    plato_id = pedir_entero("Número de plato: ")
    cantidad = pedir_entero("Cantidad: ")
    nombre = logica.agregar_item(mesa, plato_id, cantidad)
    print(f"Agregado: {cantidad} x {nombre} a la mesa {mesa}.")


def mostrar_comanda(mesa):
    comanda = logica.ver_comanda(mesa)
    print(f"\nMesa {mesa} · {comanda['comensales']} comensales · "
          f"abierta {comanda['apertura'][-5:]}")
    if comanda["nota"]:
        print(f"Nota: {comanda['nota']}")
    if not comanda["items"]:
        print("  (todavía no pidieron nada)")
    for item in comanda["items"]:
        print(f"  [{item['id']}] {item['cantidad']} x {item['nombre']}"
              f"  {formatear_precio(item['subtotal'])}")
    print(f"TOTAL: {formatear_precio(comanda['total'])}"
          f"  (por persona: {formatear_precio(comanda['por_persona'])})")
    return comanda


def opcion_ver_comanda():
    mostrar_comanda(pedir_entero("Número de mesa: "))


def opcion_quitar_item():
    mesa = pedir_entero("Número de mesa: ")
    mostrar_comanda(mesa)
    item_id = pedir_entero("Número de renglón a quitar (el que está entre [ ]): ")
    logica.quitar_item(mesa, item_id)
    print("Renglón quitado.")


def opcion_cambiar_comensales():
    mesa = pedir_entero("Número de mesa: ")
    comensales = pedir_entero("Nueva cantidad de comensales: ")
    logica.cambiar_comensales(mesa, comensales)
    print(f"La mesa {mesa} ahora tiene {comensales} comensales.")


def opcion_cerrar_mesa():
    mesa = pedir_entero("Número de mesa: ")
    mostrar_comanda(mesa)
    medio = elegir_de_lista("Medio de pago:", logica.MEDIOS_PAGO)
    total = logica.cerrar_mesa(mesa, medio)
    print(f"Mesa {mesa} cerrada: {formatear_precio(total)} en {medio}.")


def opcion_cancelar_mesa():
    mesa = pedir_entero("Número de mesa: ")
    logica.cancelar_mesa(mesa)
    print(f"Mesa {mesa} cancelada (no quedó registrada como venta).")


# ---------------------------------------------------------------------------
# Resumen
# ---------------------------------------------------------------------------

def opcion_resumen():
    fecha = input("Fecha AAAA-MM-DD (Enter para hoy): ").strip() or None
    r = logica.resumen_del_dia(fecha)

    print(f"\n=== RESUMEN DEL {r['fecha']} ===")
    if r["mesas"] == 0:
        print("No hay mesas cerradas en esa fecha.")
        return
    print(f"Total vendido:      {formatear_precio(r['total'])}")
    print(f"Mesas atendidas:    {r['mesas']}")
    print(f"Comensales:         {r['comensales']}")
    print(f"Promedio x persona: {formatear_precio(r['promedio_por_persona'])}")

    print("\nPor medio de pago:")
    for medio, monto in r["por_medio_pago"].items():
        print(f"  {medio:<14} {formatear_precio(monto)}")

    print("\nPlatos más vendidos:")
    for plato in r["platos_mas_vendidos"]:
        print(f"  {plato['cantidad']:>3} x {plato['nombre']}")


# ---------------------------------------------------------------------------
# Menú principal
# ---------------------------------------------------------------------------

OPCIONES = {
    "1": ("Ver salón (mesas abiertas)", opcion_ver_salon),
    "2": ("Abrir mesa", opcion_abrir_mesa),
    "3": ("Agregar a una mesa", opcion_agregar_a_mesa),
    "4": ("Ver comanda de una mesa", opcion_ver_comanda),
    "5": ("Quitar algo de una mesa", opcion_quitar_item),
    "6": ("Cambiar comensales", opcion_cambiar_comensales),
    "7": ("Cerrar mesa", opcion_cerrar_mesa),
    "8": ("Cancelar mesa sin consumo", opcion_cancelar_mesa),
    "9": ("Resumen del día", opcion_resumen),
    "10": ("Ver carta", mostrar_platos),
    "11": ("Agregar plato a la carta", opcion_agregar_plato),
    "12": ("Cambiar precio", opcion_cambiar_precio),
}


def main():
    while True:
        print("\n--- RESTAURANTE ---")
        for clave, (texto, _) in OPCIONES.items():
            print(f"{clave:>2}. {texto}")
        print(" 0. Salir")
        opcion = input("Elegí una opción: ").strip()

        if opcion == "0":
            break
        if opcion not in OPCIONES:
            print("Opción inválida.")
            continue

        _, funcion = OPCIONES[opcion]
        try:
            funcion()
        except ErrorRestaurante as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    main()
