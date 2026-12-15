import sqlite3

CATEGORIAS = ["entrada", "principal", "postre", "bebida"]


def conectar():
    return sqlite3.connect("restaurante.db")


def formatear_precio(precio):
    return "$" + f"{precio:,}".replace(",", ".")


def agregar_plato():
    nombre = input("Nombre del plato: ").strip()

    try:
        precio = int(input("Precio (sin puntos ni $): "))
    except ValueError:
        print("Tenés que ingresar un número válido.")
        return
    print("Categorías:", ", ".join(CATEGORIAS))
    categoria = input("Categoría: ").strip().lower()
    

    if categoria not in CATEGORIAS:
        print("Categoría inválida, no se guardó el plato.")
        return

    conexion = conectar()
    conexion.execute(
        "INSERT INTO plato (nombre, precio, categoria) VALUES (?, ?, ?)",
        (nombre, precio, categoria),
    )
    conexion.commit()
    conexion.close()
    print(f"Plato '{nombre}' guardado.")


def listar_platos():
    conexion = conectar()
    filas = conexion.execute(
        "SELECT id, nombre, precio, categoria FROM plato ORDER BY categoria, nombre"
    ).fetchall()
    conexion.close()

    if not filas:
        print("Todavía no hay platos cargados.")
        return

    for id_plato, nombre, precio, categoria in filas:
        print(f"{id_plato}. {nombre} - {formatear_precio(precio)} ({categoria})")

def cambiar_precio():
    listar_platos()

    try:
        id_plato = int(input("Número de plato: "))
        nuevo_precio = int(input("Nuevo precio: "))
    except ValueError:
        print("Tenés que ingresar un número válido.")
        return
    conexion = conectar()
    conexion.execute(
        "UPDATE plato SET precio = ? WHERE id = ? ",
        (nuevo_precio, id_plato),
    )
    conexion.commit()
    conexion.close()
    print("Se actualizo el precio.")

def main():
    while True:
        print("\n--- MENÚ DEL RESTAURANTE ---")
        print("1. Agregar plato")
        print("2. Ver platos")
        print("3. Actualizar precio")
        print("0. Salir")
        opcion = input("Elegí una opción: ")

        if opcion == "1":
            agregar_plato()
        elif opcion == "2":
            listar_platos()
        elif opcion == "3":
            cambiar_precio()
        elif opcion == "0":
            break
        else:
            print("Opción inválida.")


if __name__ == "__main__":
    main()