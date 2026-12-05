import io
from contextlib import redirect_stdout
from datetime import date, timedelta

from database.conexion import ConexionDB
from models.reserva import Reserva
from models.usuario import Administrador, Cliente, Usuario

db = ConexionDB()
db.crear_tablas()
resultados = []
CLAVE = "Clave2026"


def verificar(descripcion, condicion):
    resultados.append(bool(condicion))
    print(("  [OK]    " if condicion else "  [FALLA] ") + descripcion)


def lanza(excepcion, funcion, *args):
    """True si la función lanza justamente esa excepción."""
    try:
        funcion(*args)
    except excepcion:
        return True
    except Exception:
        return False
    return False


def cupos(id_paquete):
    return db.consultar("SELECT cupos FROM paquetes WHERE id_paquete = %s",
                        (id_paquete,))[0]["cupos"]


def limpiar():
    db.ejecutar("DELETE FROM reservas WHERE id_paquete IN "
                "(SELECT id_paquete FROM paquetes WHERE nombre LIKE %s)", ("PRUEBA%",))
    db.ejecutar("DELETE FROM reservas WHERE id_usuario IN "
                "(SELECT id_usuario FROM usuarios WHERE email LIKE %s)", ("prueba%",))
    db.ejecutar("DELETE FROM usuarios WHERE email LIKE %s", ("prueba%",))
    db.ejecutar("DELETE FROM paquetes WHERE nombre LIKE %s", ("PRUEBA%",))
    db.ejecutar("DELETE FROM destinos WHERE nombre LIKE %s", ("PRUEBA%",))


limpiar()
try:
    print("\n--- ABSTRACCIÓN Y ENCAPSULAMIENTO ---")
    verificar("Usuario es abstracta (no se puede instanciar)",
              lanza(TypeError, Usuario, 1, "A", "a@a.cl", None, "x"))
    cliente = Cliente.registrar(db, "Cliente Prueba", "prueba_cliente@test.cl", "11.111.111-1", CLAVE)
    admin = Administrador.registrar(db, "Admin Prueba", "prueba_admin@test.cl", None, CLAVE)
    verificar("Se registran un Cliente y un Administrador",
              cliente.id_usuario and admin.id_usuario)
    fila = db.consultar("SELECT password_hash FROM usuarios WHERE email = %s",
                        ("prueba_cliente@test.cl",))[0]
    verificar("La contraseña se guarda como hash bcrypt, no en texto plano",
              fila["password_hash"] != CLAVE and fila["password_hash"].startswith("$2"))
    verificar("El objeto no expone el hash (sin getter)", not hasattr(cliente, "password_hash"))
    verificar("Correo duplicado rechazado",
              lanza(ValueError, Cliente.registrar, db, "Otro", "prueba_cliente@test.cl", None, CLAVE))
    verificar("Correo inválido rechazado",
              lanza(ValueError, Cliente.registrar, db, "Otro", "sin-arroba", None, CLAVE))
    verificar("Contraseña débil rechazada",
              lanza(ValueError, Cliente.registrar, db, "Otro", "prueba_x@test.cl", None, "123"))
    verificar("Nombre vacío rechazado",
              lanza(ValueError, Cliente.registrar, db, "  ", "prueba_y@test.cl", None, CLAVE))

    print("\n--- LOGIN, HERENCIA Y POLIMORFISMO ---")
    u1 = Usuario.iniciar_sesion(db, "prueba_cliente@test.cl", CLAVE)
    u2 = Usuario.iniciar_sesion(db, "prueba_admin@test.cl", CLAVE)
    verificar("Login correcto devuelve un Cliente", isinstance(u1, Cliente))
    verificar("Login correcto devuelve un Administrador", isinstance(u2, Administrador))
    verificar("Clave incorrecta -> None", Usuario.iniciar_sesion(db, "prueba_cliente@test.cl", "Mala1234") is None)
    verificar("Usuario inexistente -> None", Usuario.iniciar_sesion(db, "noexiste@test.cl", CLAVE) is None)
    verificar("Inyección SQL en el login no da acceso",
              Usuario.iniciar_sesion(db, "' OR '1'='1", "' OR '1'='1") is None)
    menus = []
    for u in (u1, u2):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            u.mostrar_menu()
        menus.append(buffer.getvalue())
    verificar("mostrar_menu() es distinto en cada subclase (polimorfismo)",
              "CLIENTE" in menus[0] and "ADMINISTRADOR" in menus[1])

    print("\n--- RESERVAS ---")
    d1 = db.ejecutar("INSERT INTO destinos (nombre, ubicacion, descripcion, costo) VALUES (%s,%s,%s,%s)",
                     ("PRUEBA_Atacama", "Chile", "test", 100000))
    d2 = db.ejecutar("INSERT INTO destinos (nombre, ubicacion, descripcion, costo) VALUES (%s,%s,%s,%s)",
                     ("PRUEBA_Cusco", "Perú", "test", 150000))
    inicio = date.today() + timedelta(days=30)
    id_p = db.ejecutar(
        "INSERT INTO paquetes (nombre, fecha_inicio, fecha_fin, cupos, precio_total) VALUES (%s,%s,%s,%s,%s)",
        ("PRUEBA_Paquete", inicio, inicio + timedelta(days=7), 3, 250000))
    db.ejecutar("INSERT INTO paquete_destinos (id_paquete, id_destino) VALUES (%s,%s)", (id_p, d1))
    db.ejecutar("INSERT INTO paquete_destinos (id_paquete, id_destino) VALUES (%s,%s)", (id_p, d2))

    reserva = u1.registrar_reserva(db, id_p, 2)
    verificar("Reserva de 2 personas confirmada", reserva.id_reserva is not None)
    verificar("Los cupos bajan de 3 a 1", cupos(id_p) == 1)
    verificar("Monto = precio del paquete x 2 personas", reserva.monto_total == 500000)
    verificar("Reservar más personas que cupos se rechaza",
              lanza(ValueError, u1.registrar_reserva, db, id_p, 2))
    verificar("Tras el rechazo los cupos siguen en 1 (transacción atómica)", cupos(id_p) == 1)
    verificar("Cantidad 0 rechazada", lanza(ValueError, Reserva, u1.id_usuario, id_p, 0))
    verificar("Un administrador no puede reservar",
              lanza(ValueError, Reserva(admin.id_usuario, id_p, 1).crear_reserva, db))
    verificar("Paquete inexistente rechazado",
              lanza(ValueError, Reserva(u1.id_usuario, 999999, 1).crear_reserva, db))

    print("\n--- HISTORIAL Y CANCELACIÓN ---")
    verificar("El cliente ve 1 reserva en su historial", len(u1.ver_historial(db)) == 1)
    verificar("El administrador ve la reserva en el listado general",
              any(r["id_reserva"] == reserva.id_reserva for r in u2.ver_todas_las_reservas(db)))
    verificar("Cancelar una reserva ajena se rechaza",
              lanza(ValueError, Reserva.cancelar_reserva, db, reserva.id_reserva, u2.id_usuario))
    verificar("Cancelar la reserva propia funciona", u1.cancelar_reserva(db, reserva.id_reserva))
    verificar("Los cupos vuelven a 3", cupos(id_p) == 3)
    verificar("Cancelar dos veces se rechaza",
              lanza(ValueError, u1.cancelar_reserva, db, reserva.id_reserva))
finally:
    limpiar()
    db.cerrar()

print(f"\nResultado: {sum(resultados)}/{len(resultados)} pruebas OK")