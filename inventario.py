import sqlite3
from typing import Optional

# Intentamos importar colorama para mejorar la experiencia en la terminal (requisito opcional).
# Si no está instalado, definimos colores vacíos para que el programa funcione igual.
try:
    from colorama import Fore, Style, init
    init(autoreset=True)
    COLOR_DISPONIBLE = True
except ImportError:
    class _SinColor:
        def __getattr__(self, _):
            return ""
    Fore = Style = _SinColor()
    COLOR_DISPONIBLE = False

DB_NAME = "inventario.db"


def obtener_conexion() -> sqlite3.Connection:
    """Crea y devuelve una conexión a la base de datos SQLite."""
    conexion = sqlite3.connect(DB_NAME)
    # Permite acceder a las columnas por nombre (ej. fila["nombre"])
    conexion.row_factory = sqlite3.Row
    return conexion


def inicializar_bd() -> None:
    """Crea la base de datos 'inventario.db' y la tabla 'productos' si no existen."""
    sql_crear_tabla = """
    CREATE TABLE IF NOT EXISTS productos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        descripcion TEXT,
        cantidad INTEGER NOT NULL,
        precio REAL NOT NULL,
        categoria TEXT
    );
    """
    with obtener_conexion() as conexion:
        conexion.execute(sql_crear_tabla)
        conexion.commit()


def leer_entero(mensaje: str, permitir_cero: bool = True, minimo: Optional[int] = None) -> int:
    """Solicita un número entero validado al usuario."""
    while True:
        valor_str = input(mensaje).strip()
        try:
            valor = int(valor_str)
            if not permitir_cero and valor == 0:
                print(f"{Fore.RED}El valor no puede ser cero.")
                continue
            if minimo is not None and valor < minimo:
                print(f"{Fore.RED}El valor debe ser mayor o igual a {minimo}.")
                continue
            return valor
        except ValueError:
            print(f"{Fore.RED}Entrada inválida. Ingresa un número entero.")


def leer_flotante(mensaje: str, minimo: float = 0.0) -> float:
    """Solicita un número decimal (REAL) validado al usuario."""
    while True:
        valor_str = input(mensaje).strip().replace(",", ".")
        try:
            valor = float(valor_str)
            if valor < minimo:
                print(f"{Fore.RED}El valor debe ser mayor o igual a {minimo}.")
                continue
            return valor
        except ValueError:
            print(f"{Fore.RED}Entrada inválida. Ingresa un número válido (ej. 1500.50).")


def leer_texto_no_vacio(mensaje: str) -> str:
    """Solicita una cadena de texto obligatoria (no vacía)."""
    while True:
        texto = input(mensaje).strip()
        if texto:
            return texto
        print(f"{Fore.RED}Este campo es obligatorio y no puede quedar vacío.")


def mostrar_productos(filas: list[sqlite3.Row], titulo: str = "PRODUCTOS REGISTRADOS") -> None:
    """Muestra una lista de productos formateada en la terminal."""
    print(f"\n{Fore.CYAN}{Style.BRIGHT}=== {titulo} ===")
    if not filas:
        print(f"{Fore.YELLOW}No se encontraron productos para mostrar.")
        return

    for fila in filas:
        precio_formateado = f"${fila['precio']:.2f}"
        desc = fila["descripcion"] if fila["descripcion"] else "-"
        cat = fila["categoria"] if fila["categoria"] else "-"
        print(
            f"{Fore.GREEN}ID: {fila['id']}{Style.RESET_ALL} | "
            f"{Fore.WHITE}{Style.BRIGHT}{fila['nombre']}{Style.RESET_ALL} | "
            f"Categoría: {cat} | "
            f"Cantidad: {Fore.YELLOW}{fila['cantidad']}{Style.RESET_ALL} | "
            f"Precio: {Fore.CYAN}{precio_formateado}{Style.RESET_ALL} | "
            f"Descripción: {desc}"
        )


def registrar_producto() -> None:
    """Registra un nuevo producto en la tabla 'productos'."""
    print(f"\n{Fore.BLUE}{Style.BRIGHT}--- Registrar Nuevo Producto ---")
    nombre = leer_texto_no_vacio("Nombre del producto (obligatorio): ")
    descripcion = input("Descripción breve (opcional): ").strip()
    cantidad = leer_entero("Cantidad disponible (entero >= 0): ", minimo=0)
    precio = leer_flotante("Precio del producto (ej. 999.99): ", minimo=0.0)
    categoria = input("Categoría (opcional): ").strip()

    sql = """
    INSERT INTO productos (nombre, descripcion, cantidad, precio, categoria)
    VALUES (?, ?, ?, ?, ?);
    """
    with obtener_conexion() as conexion:
        cursor = conexion.execute(sql, (nombre, descripcion, cantidad, precio, categoria))
        conexion.commit()
        nuevo_id = cursor.lastrowid

    print(f"{Fore.GREEN}¡Producto registrado con éxito! ID asignado: {nuevo_id}")


def visualizar_productos() -> None:
    """Consulta y muestra todos los productos registrados."""
    sql = "SELECT id, nombre, descripcion, cantidad, precio, categoria FROM productos ORDER BY id ASC;"
    with obtener_conexion() as conexion:
        filas = conexion.fetchall(sql) if hasattr(conexion, "fetchall") else conexion.execute(sql).fetchall()
    mostrar_productos(filas, "LISTADO COMPLETO DE PRODUCTOS")


def buscar_producto_por_id(id_producto: int) -> Optional[sqlite3.Row]:
    """Busca un único producto por su ID y devuelve la fila o None."""
    sql = "SELECT id, nombre, descripcion, cantidad, precio, categoria FROM productos WHERE id = ?;"
    with obtener_conexion() as conexion:
        return conexion.execute(sql, (id_producto,)).fetchone()


def actualizar_producto() -> None:
    """Actualiza los datos de un producto existente buscándolo por su ID."""
    print(f"\n{Fore.BLUE}{Style.BRIGHT}--- Actualizar Producto por ID ---")
    id_producto = leer_entero("Ingresa el ID del producto a actualizar: ", minimo=1)
    producto = buscar_producto_por_id(id_producto)

    if not producto:
        print(f"{Fore.RED}No existe ningún producto con el ID {id_producto}.")
        return

    mostrar_productos([producto], "PRODUCTO ACTUAL")
    print(f"{Fore.YELLOW}Deja el campo en blanco y presiona Enter si deseas mantener el valor actual.")

    nuevo_nombre = input(f"Nuevo nombre [{producto['nombre']}]: ").strip()
    nombre_final = nuevo_nombre if nuevo_nombre else producto["nombre"]

    nueva_desc = input(f"Nueva descripción [{producto['descripcion'] or '-'}]: ").strip()
    desc_final = nueva_desc if nueva_desc else producto["descripcion"]

    nueva_cat = input(f"Nueva categoría [{producto['categoria'] or '-'}]: ").strip()
    cat_final = nueva_cat if nueva_cat else producto["categoria"]

    while True:
        cant_str = input(f"Nueva cantidad [{producto['cantidad']}]: ").strip()
        if not cant_str:
            cantidad_final = producto["cantidad"]
            break
        try:
            cantidad_final = int(cant_str)
            if cantidad_final < 0:
                print(f"{Fore.RED}La cantidad no puede ser negativa.")
                continue
            break
        except ValueError:
            print(f"{Fore.RED}Ingresa un número entero válido.")

    while True:
        precio_str = input(f"Nuevo precio [{producto['precio']}]: ").strip().replace(",", ".")
        if not precio_str:
            precio_final = producto["precio"]
            break
        try:
            precio_final = float(precio_str)
            if precio_final < 0:
                print(f"{Fore.RED}El precio no puede ser negativo.")
                continue
            break
        except ValueError:
            print(f"{Fore.RED}Ingresa un número válido.")

    sql = """
    UPDATE productos
    SET nombre = ?, descripcion = ?, cantidad = ?, precio = ?, categoria = ?
    WHERE id = ?;
    """
    with obtener_conexion() as conexion:
        conexion.execute(
            sql,
            (nombre_final, desc_final, cantidad_final, precio_final, cat_final, id_producto),
        )
        conexion.commit()

    print(f"{Fore.GREEN}Producto con ID {id_producto} actualizado correctamente.")


def eliminar_producto() -> None:
    """Elimina un producto de la base de datos mediante su ID."""
    print(f"\n{Fore.BLUE}{Style.BRIGHT}--- Eliminar Producto por ID ---")
    id_producto = leer_entero("Ingresa el ID del producto a eliminar: ", minimo=1)
    producto = buscar_producto_por_id(id_producto)

    if not producto:
        print(f"{Fore.RED}No existe ningún producto con el ID {id_producto}.")
        return

    mostrar_productos([producto], "PRODUCTO A ELIMINAR")
    confirmacion = input(f"{Fore.RED}¿Seguro que deseas eliminar este producto? (s/n): ").strip().lower()

    if confirmacion == "s":
        with obtener_conexion() as conexion:
            conexion.execute("DELETE FROM productos WHERE id = ?;", (id_producto,))
            conexion.commit()
        print(f"{Fore.GREEN}Producto con ID {id_producto} eliminado.")
    else:
        print(f"{Fore.YELLOW}Operación cancelada.")


def buscar_productos() -> None:
    """Busca productos por ID (obligatorio) o de forma opcional por nombre o categoría."""
    print(f"\n{Fore.BLUE}{Style.BRIGHT}--- Buscar Productos ---")
    print("1. Buscar por ID")
    print("2. Buscar por nombre (opcional)")
    print("3. Buscar por categoría (opcional)")

    opcion = input("Elige una opción de búsqueda (1-3): ").strip()

    if opcion == "1":
        id_producto = leer_entero("Ingresa el ID: ", minimo=1)
        producto = buscar_producto_por_id(id_producto)
        mostrar_productos([producto] if producto else [], f"RESULTADO POR ID ({id_producto})")
    elif opcion == "2":
        termino = leer_texto_no_vacio("Ingresa el nombre o parte del nombre: ")
        sql = "SELECT id, nombre, descripcion, cantidad, precio, categoria FROM productos WHERE nombre LIKE ? ORDER BY id ASC;"
        with obtener_conexion() as conexion:
            filas = conexion.execute(sql, (f"%{termino}%",)).fetchall()
        mostrar_productos(filas, f"RESULTADOS POR NOMBRE: '{termino}'")
    elif opcion == "3":
        termino = leer_texto_no_vacio("Ingresa la categoría o parte de ella: ")
        sql = "SELECT id, nombre, descripcion, cantidad, precio, categoria FROM productos WHERE categoria LIKE ? ORDER BY id ASC;"
        with obtener_conexion() as conexion:
            filas = conexion.execute(sql, (f"%{termino}%",)).fetchall()
        mostrar_productos(filas, f"RESULTADOS POR CATEGORÍA: '{termino}'")
    else:
        print(f"{Fore.RED}Opción no válida.")


def reporte_bajo_stock() -> None:
    """Muestra los productos con cantidad igual o inferior a un límite especificado."""
    print(f"\n{Fore.BLUE}{Style.BRIGHT}--- Reporte de Stock Bajo / Límite ---")
    limite = leer_entero("Mostrar productos con cantidad igual o inferior a: ", minimo=0)

    sql = """
    SELECT id, nombre, descripcion, cantidad, precio, categoria
    FROM productos
    WHERE cantidad <= ?
    ORDER BY cantidad ASC, id ASC;
    """
    with obtener_conexion() as conexion:
        filas = conexion.execute(sql, (limite,)).fetchall()

    mostrar_productos(filas, f"PRODUCTOS CON CANTIDAD <= {limite}")


def mostrar_menu() -> None:
    """Imprime el menú principal en la terminal."""
    print(f"\n{Fore.MAGENTA}{Style.BRIGHT}==========================================")
    print("       SISTEMA DE GESTIÓN DE INVENTARIO")
    print(f"=========================================={Style.RESET_ALL}")
    print("1. Registrar nuevo producto")
    print("2. Visualizar productos registrados")
    print("3. Actualizar producto por ID")
    print("4. Eliminar producto por ID")
    print("5. Buscar producto (ID / Nombre / Categoría)")
    print("6. Reporte por límite de cantidad")
    print("7. Salir")


def main() -> None:
    """Función principal que inicializa la BD y controla el bucle del menú."""
    inicializar_bd()
    if not COLOR_DISPONIBLE:
        print("Nota: 'colorama' no está instalado. Puedes instalarlo con: pip install colorama")

    while True:
        mostrar_menu()
        opcion = input(f"\n{Fore.CYAN}Selecciona una opción (1-7): ").strip()

        if opcion == "1":
            registrar_producto()
        elif opcion == "2":
            visualizar_productos()
        elif opcion == "3":
            actualizar_producto()
        elif opcion == "4":
            eliminar_producto()
        elif opcion == "5":
            buscar_productos()
        elif opcion == "6":
            reporte_bajo_stock()
        elif opcion == "7":
            print(f"{Fore.GREEN}¡Hasta luego! Saliendo del programa...")
            break
        else:
            print(f"{Fore.RED}Opción inválida. Por favor, elige un número del 1 al 7.")


if __name__ == "__main__":
    main()