"""Punto de entrada y control de acceso seguro para Viajes Aventura."""

from getpass import getpass
from database.conexion import ConexionDB
from models.usuario import Administrador, Cliente, EMAIL_ADMIN_PRINCIPAL, Usuario
from models.reserva import Reserva
from utils.seguridad import encriptar_password, verificar_password
from utils.validaciones import (
    validar_email,
    validar_entero_positivo,
    validar_monto_positivo,
    validar_no_vacio,
    validar_rango_fechas,
)

MAX_INTENTOS_LOGIN = 3


def inicializar_admin_por_defecto(db: ConexionDB) -> None:
    """Crea o asegura el Administrador Principal protegido al iniciar el sistema."""
    admins = db.consultar(
        "SELECT id_usuario FROM usuarios WHERE email = %s LIMIT 1",
        (EMAIL_ADMIN_PRINCIPAL,),
    )
    if not admins:
        admin_base = Administrador(
            nombre="Administrador Principal",
            email=EMAIL_ADMIN_PRINCIPAL,
            password_hash=encriptar_password("Admin2026"),
            nivel_acceso="PRINCIPAL",
        )
        admin_base.registrar(db)
        print(
            f"[INFO] Administrador Principal creado -> Correo: {EMAIL_ADMIN_PRINCIPAL} | Clave: Admin2026"
        )
    else:
        db.ejecutar(
            "UPDATE usuarios SET rol = 'administrador', nivel_acceso = 'PRINCIPAL' WHERE email = %s",
            (EMAIL_ADMIN_PRINCIPAL,),
        )


def leer_password_oculta(mensaje: str = "Contraseña: ") -> str:
    """Lee contraseña ocultando caracteres en consola (con respaldo si el IDE no soporta TTY)."""
    try:
        return getpass(mensaje)
    except Exception:
        return input(mensaje)


def registrar_cliente(db: ConexionDB) -> None:
    """Flujo de registro de un nuevo usuario/cliente con validación estricta y hashing bcrypt."""
    print("\n--- REGISTRO DE NUEVO USUARIO (CLIENTE) ---")
    try:
        nombre = validar_no_vacio(input("Nombre completo: "), "Nombre")
        email = validar_email(input("Correo electrónico: "))
        preferencias = input("Preferencias de viaje (opcional, ej. Aventura/Playa): ").strip() or "General"

        print("Requisitos clave: mín. 8 caracteres, 1 mayúscula, 1 minúscula y 1 número.")
        clave1 = leer_password_oculta("Ingrese contraseña: ")
        clave2 = leer_password_oculta("Confirme contraseña: ")

        if clave1 != clave2:
            raise ValueError("Las contraseñas ingresadas no coinciden.")

        password_hash = encriptar_password(clave1)
        nuevo_cliente = Cliente(
            nombre=nombre,
            email=email,
            password_hash=password_hash,
            preferencias=preferencias,
        )
        id_generado = nuevo_cliente.registrar(db)
        print(f"\n[OK] Registro exitoso. Bienvenido/a {nombre} (ID Usuario: {id_generado}).")

    except ValueError as e:
        print(f"\n[ERROR DE VALIDACIÓN] {e}")
    except RuntimeError as e:
        print(f"\n[ERROR DEL SISTEMA] {e}")


def autenticar_usuario(db: ConexionDB):
    """Autentica credenciales con límite de 3 intentos y mensajes genéricos de seguridad."""
    print("\n--- INICIO DE SESIÓN ---")
    intentos = 0

    while intentos < MAX_INTENTOS_LOGIN:
        try:
            email = validar_email(input("Correo electrónico: "))
            password = leer_password_oculta("Contraseña: ")

            usuario = Usuario.iniciar_sesion(email, db)

            # Mensaje genérico para evitar enumeración de correos registrados
            if usuario is None or not verificar_password(password, usuario.password_hash):
                intentos += 1
                restantes = MAX_INTENTOS_LOGIN - intentos
                print(f"[ACCESO DENEGADO] Credenciales inválidas. Intentos restantes: {restantes}.")
                continue

            print(f"\n[OK] Sesión iniciada como {usuario.nombre} | Perfil: {usuario.rol.upper()}")
            return usuario

        except ValueError as e:
            intentos += 1
            restantes = MAX_INTENTOS_LOGIN - intentos
            print(f"[ERROR] {e} Intentos restantes: {restantes}.")
        except RuntimeError as e:
            print(f"\n[ERROR DEL SISTEMA] {e}")
            return None

    print("\n[BLOQUEO DE SEGURIDAD] Se superó el máximo de intentos fallidos.")
    return None


def menu_cliente(cliente: Cliente, db: ConexionDB) -> None:
    """Ejecuta las acciones disponibles para el rol Cliente."""
    while True:
        print(f"\n=== MENÚ USUARIO / CLIENTE ({cliente.nombre}) ===")
        for opcion in cliente.mostrar_menu():
            print(opcion)

        eleccion = input("Seleccione una opción: ").strip()

        try:
            if eleccion == "1":
                destinos = db.consultar("SELECT * FROM destinos ORDER BY nombre")
                print("\n--- DESTINOS DISPONIBLES ---")
                if not destinos:
                    print("No hay destinos registrados actualmente.")
                for d in destinos:
                    print(f"ID {d['id_destino']} | {d['nombre']} ({d['ubicacion']}) - ${d['costo']:,.0f}")
                    if d["descripcion"]:
                        print(f"   Descripción: {d['descripcion']}")

            elif eleccion == "2":
                paquetes = db.consultar(
                    "SELECT * FROM paquetes WHERE cupos > 0 ORDER BY fecha_inicio"
                )
                print("\n--- PAQUETES TURÍSTICOS DISPONIBLES ---")
                if not paquetes:
                    print("No hay paquetes con cupos disponibles.")
                for p in paquetes:
                    destinos_asoc = db.consultar(
                        """
                        SELECT d.nombre FROM destinos d
                        INNER JOIN paquete_destinos pd ON d.id_destino = pd.id_destino
                        WHERE pd.id_paquete = %s
                        """,
                        (p["id_paquete"],),
                    )
                    nombres_dest = ", ".join(x["nombre"] for x in destinos_asoc) or "Sin destinos"
                    print(
                        f"ID {p['id_paquete']} | {p['nombre']} | "
                        f"{p['fecha_inicio']} al {p['fecha_fin']} | "
                        f"Cupos: {p['cupos']} | Total: ${p['precio_total']:,.0f}"
                    )
                    print(f"   Incluye: {nombres_dest}")

            elif eleccion == "3":
                id_paquete = validar_entero_positivo(input("ID del paquete a reservar: "), "ID de paquete")
                personas = validar_entero_positivo(input("Cantidad de personas: "), "Cantidad de personas")
                reserva = Reserva(
                    id_usuario=cliente.id_usuario,
                    id_paquete=id_paquete,
                    cantidad_personas=personas,
                )
                id_res = reserva.crear_reserva(db)
                print(
                    f"\n[OK] Reserva #{id_res} confirmada por un monto total de "
                    f"${reserva.monto_total:,.0f}."
                )

            elif eleccion == "4":
                historial = Reserva.listar_por_usuario(cliente.id_usuario, db)
                print("\n--- MIS RESERVAS ---")
                if not historial:
                    print("Aún no tienes reservas registradas.")
                for r in historial:
                    print(
                        f"Reserva #{r['id_reserva']} | Paquete: {r['nombre_paquete']} | "
                        f"Personas: {r['cantidad_personas']} | Total: ${r['monto_total']:,.0f} | "
                        f"Estado: {r['estado'].upper()}"
                    )

            elif eleccion == "5":
                id_res = validar_entero_positivo(input("ID de la reserva a cancelar: "), "ID de reserva")
                Reserva.cancelar_reserva(id_res, cliente.id_usuario, db)
                print(f"\n[OK] Reserva #{id_res} cancelada y cupos restaurados.")

            elif eleccion == "6":
                print("Cerrando sesión...")
                break
            else:
                print("[AVISO] Opción no válida. Intente nuevamente.")

        except ValueError as e:
            print(f"\n[ERROR DE VALIDACIÓN] {e}")
        except RuntimeError as e:
            print(f"\n[ERROR DEL SISTEMA] {e}")


def menu_administrador(admin: Administrador, db: ConexionDB) -> None:
    """Ejecuta las acciones administrativas protegidas para el rol Administrador."""
    if "CRUD_DESTINOS" not in admin.obtener_permisos():
        print("[ACCESO DENEGADO] Permisos insuficientes.")
        return

    while True:
        print(f"\n=== MENÚ ADMINISTRADOR ({admin.nombre}) ===")
        for opcion in admin.mostrar_menu():
            print(opcion)

        eleccion = input("Seleccione una opción: ").strip()

        try:
            if eleccion == "1":
                print("\n--- GESTIÓN DE DESTINOS ---")
                print("a) Crear destino | b) Listar | c) Modificar | d) Eliminar")
                sub = input("Seleccione acción: ").strip().lower()

                if sub == "a":
                    nombre = validar_no_vacio(input("Nombre del destino: "), "Nombre")
                    ubicacion = validar_no_vacio(input("Ubicación: "), "Ubicación")
                    descripcion = input("Descripción: ").strip()
                    costo = validar_monto_positivo(input("Costo por persona ($): "), "Costo")
                    nuevo_id = db.ejecutar(
                        "INSERT INTO destinos (nombre, ubicacion, descripcion, costo) VALUES (%s, %s, %s, %s)",
                        (nombre, ubicacion, descripcion, costo),
                    )
                    print(f"[OK] Destino '{nombre}' creado con ID {nuevo_id}.")

                elif sub == "b":
                    for d in db.consultar("SELECT * FROM destinos ORDER BY id_destino"):
                        print(f"ID {d['id_destino']} | {d['nombre']} ({d['ubicacion']}) | ${d['costo']:,.0f}")

                elif sub == "c":
                    id_dest = validar_entero_positivo(input("ID destino a modificar: "), "ID destino")
                    nombre = validar_no_vacio(input("Nuevo nombre: "), "Nombre")
                    ubicacion = validar_no_vacio(input("Nueva ubicación: "), "Ubicación")
                    descripcion = input("Nueva descripción: ").strip()
                    costo = validar_monto_positivo(input("Nuevo costo ($): "), "Costo")
                    db.ejecutar(
                        "UPDATE destinos SET nombre=%s, ubicacion=%s, descripcion=%s, costo=%s WHERE id_destino=%s",
                        (nombre, ubicacion, descripcion, costo, id_dest),
                    )
                    print(f"[OK] Destino ID {id_dest} actualizado.")

                elif sub == "d":
                    id_dest = validar_entero_positivo(input("ID destino a eliminar: "), "ID destino")
                    try:
                        db.ejecutar("DELETE FROM destinos WHERE id_destino=%s", (id_dest,))
                        print(f"[OK] Destino ID {id_dest} eliminado.")
                    except Exception:
                        print("[ERROR] No se puede eliminar un destino asociado a un paquete existente.")

            elif eleccion == "2":
                print("\n--- GESTIÓN DE PAQUETES TURÍSTICOS ---")
                print("a) Crear paquete con destinos | b) Listar paquetes")
                sub = input("Seleccione acción: ").strip().lower()

                if sub == "a":
                    nombre = validar_no_vacio(input("Nombre del paquete: "), "Nombre del paquete")
                    f_inicio, f_fin = validar_rango_fechas(
                        input("Fecha inicio (AAAA-MM-DD): "),
                        input("Fecha término (AAAA-MM-DD): "),
                    )
                    cupos = validar_entero_positivo(input("Cupos disponibles: "), "Cupos")

                    destinos = db.consultar("SELECT id_destino, nombre, costo FROM destinos")
                    if not destinos:
                        raise ValueError("Debe registrar al menos un destino antes de crear paquetes.")

                    print("Destinos disponibles:")
                    for d in destinos:
                        print(f"  ID {d['id_destino']}: {d['nombre']} (${d['costo']:,.0f})")

                    ids_raw = validar_no_vacio(
                        input("Ingrese IDs de destinos separados por coma (ej. 1,2): "),
                        "Destinos del paquete",
                    )
                    ids_seleccionados = [
                        validar_entero_positivo(x, "ID destino") for x in ids_raw.split(",")
                    ]

                    with db.transaccion() as cur:
                        formato_in = ",".join(["%s"] * len(ids_seleccionados))
                        cur.execute(
                            f"SELECT id_destino, costo FROM destinos WHERE id_destino IN ({formato_in})",
                            tuple(ids_seleccionados),
                        )
                        encontrados = cur.fetchall()
                        if len(encontrados) != len(set(ids_seleccionados)):
                            raise ValueError("Uno o más IDs de destino ingresados no existen.")

                        precio_total = sum(float(item["costo"]) for item in encontrados)
                        cur.execute(
                            """
                            INSERT INTO paquetes (nombre, fecha_inicio, fecha_fin, cupos, precio_total)
                            VALUES (%s, %s, %s, %s, %s)
                            """,
                            (nombre, f_inicio, f_fin, cupos, precio_total),
                        )
                        id_paquete = cur.lastrowid

                        for item in encontrados:
                            cur.execute(
                                "INSERT INTO paquete_destinos (id_paquete, id_destino) VALUES (%s, %s)",
                                (id_paquete, item["id_destino"]),
                            )

                    print(
                        f"[OK] Paquete '{nombre}' (ID {id_paquete}) creado. "
                        f"Precio total calculado: ${precio_total:,.0f}."
                    )

                elif sub == "b":
                    for p in db.consultar("SELECT * FROM paquetes ORDER BY id_paquete"):
                        print(
                            f"ID {p['id_paquete']} | {p['nombre']} | "
                            f"{p['fecha_inicio']} al {p['fecha_fin']} | "
                            f"Cupos: {p['cupos']} | Total: ${p['precio_total']:,.0f}"
                        )

            elif eleccion == "3":
                reservas = Reserva.listar_todas(db)
                print("\n--- TODAS LAS RESERVAS DEL SISTEMA ---")
                if not reservas:
                    print("No existen reservas registradas.")
                for r in reservas:
                    print(
                        f"Reserva #{r['id_reserva']} | Cliente: {r['nombre_cliente']} ({r['email_cliente']}) | "
                        f"Paquete: {r['nombre_paquete']} | Personas: {r['cantidad_personas']} | "
                        f"Total: ${r['monto_total']:,.0f} | Estado: {r['estado'].upper()}"
                    )

            elif eleccion == "4":
                if "GESTIONAR_USUARIOS" not in admin.obtener_permisos():
                    print("[ACCESO DENEGADO] Sin permiso para gestionar usuarios.")
                    continue

                usuarios = admin.listar_usuarios(db)
                print("\n--- USUARIOS REGISTRADOS EN EL SISTEMA ---")
                for u in usuarios:
                    etiqueta_nivel = f" ({u['nivel_acceso']})" if u["nivel_acceso"] else ""
                    print(
                        f"ID {u['id_usuario']} | {u['nombre']} | {u['email']} | "
                        f"Rol: {u['rol'].upper()}{etiqueta_nivel}"
                    )

                print("\na) Cambiar rol de un usuario | b) Eliminar un usuario | c) Volver")
                sub = input("Seleccione acción: ").strip().lower()

                if sub == "a":
                    id_obj = validar_entero_positivo(input("Ingrese el ID del usuario: "), "ID usuario")
                    print("Seleccione nuevo rol: 1) Administrador (trabajador) | 2) Cliente")
                    rol_op = input("Opción: ").strip()
                    if rol_op == "1":
                        nuevo_rol = "administrador"
                    elif rol_op == "2":
                        nuevo_rol = "cliente"
                    else:
                        raise ValueError("Opción de rol inválida. Ingrese 1 o 2.")

                    admin.asignar_rol(id_obj, nuevo_rol, db)
                    print(f"[OK] Rol del usuario ID {id_obj} actualizado a {nuevo_rol.upper()}.")

                elif sub == "b":
                    id_obj = validar_entero_positivo(input("Ingrese el ID del usuario a eliminar: "), "ID usuario")
                    confirmar = input(
                        f"¿Confirma eliminar definitivamente al usuario ID {id_obj}? (s/n): "
                    ).strip().lower()
                    if confirmar == "s":
                        nombre_borrado = admin.eliminar_usuario(id_obj, db)
                        print(f"[OK] Usuario '{nombre_borrado}' (ID {id_obj}) eliminado del sistema.")
                    else:
                        print("[AVISO] Operación cancelada.")

            elif eleccion == "5":
                print("Cerrando sesión de administrador...")
                break
            else:
                print("[AVISO] Opción no válida. Intente nuevamente.")

        except ValueError as e:
            print(f"\n[ERROR DE VALIDACIÓN] {e}")
        except RuntimeError as e:
            print(f"\n[ERROR DEL SISTEMA] {e}")


def main() -> None:
    db = ConexionDB()
    try:
        db.crear_tablas()
        inicializar_admin_por_defecto(db)
    except ConnectionError as e:
        print(f"[ERROR CRÍTICO DE CONEXIÓN] {e}")
        return

    try:
        while True:
            print("\n==========================================")
            print("   VIAJES AVENTURA - SISTEMA DE GESTIÓN   ")
            print("==========================================")
            print("1. Iniciar sesión")
            print("2. Registrarse como nuevo usuario")
            print("3. Salir")

            opcion = input("Seleccione una opción: ").strip()

            if opcion == "1":
                usuario = autenticar_usuario(db)
                if isinstance(usuario, Administrador):
                    menu_administrador(usuario, db)
                elif isinstance(usuario, Cliente):
                    menu_cliente(usuario, db)
            elif opcion == "2":
                registrar_cliente(db)
            elif opcion == "3":
                print("Saliendo del sistema. ¡Hasta pronto!")
                break
            else:
                print("[AVISO] Ingrese 1, 2 o 3.")
    finally:
        db.cerrar()


if __name__ == "__main__":
    main()