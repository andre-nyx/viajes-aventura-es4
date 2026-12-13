"""Servidor web profesional para Viajes Aventura (Flask + MySQL + RBAC)."""

import os
import time
from functools import wraps
from dotenv import load_dotenv
from flask import Flask, flash, g, redirect, render_template, request, session, url_for

from database.conexion import ConexionDB
from models.reserva import Reserva
from models.usuario import Administrador, Cliente, EMAIL_ADMIN_PRINCIPAL, Usuario
from utils.seguridad import encriptar_password, verificar_password
from utils.validaciones import (
    validar_email,
    validar_entero_positivo,
    validar_monto_positivo,
    validar_no_vacio,
    validar_rango_fechas,
)

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "viajes_aventura_secret_key_2026")

MAX_INTENTOS_LOGIN = 3
SEGUNDOS_BLOQUEO = 60


# --- GESTIÓN DE CONEXIÓN POR PETICIÓN ---
def obtener_db() -> ConexionDB:
    if "db" not in g:
        g.db = ConexionDB()
    return g.db


@app.teardown_appcontext
def cerrar_db(exception=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.cerrar()


def inicializar_sistema() -> None:
    """Crea tablas y asegura el Administrador Principal al iniciar el servidor."""
    db = ConexionDB()
    try:
        db.crear_tablas()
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
        else:
            db.ejecutar(
                "UPDATE usuarios SET rol = 'administrador', nivel_acceso = 'PRINCIPAL' WHERE email = %s",
                (EMAIL_ADMIN_PRINCIPAL,),
            )
    finally:
        db.cerrar()


# --- DECORADORES DE CONTROL DE ACCESO (RBAC) ---
def login_requerido(vista):
    @wraps(vista)
    def envuelta(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Debes iniciar sesión para acceder a esta sección.", "warning")
            return redirect(url_for("login"))
        return vista(*args, **kwargs)

    return envuelta


def admin_requerido(vista):
    @wraps(vista)
    def envuelta(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Debes iniciar sesión para continuar.", "warning")
            return redirect(url_for("login"))
        if session.get("usuario_rol") != "administrador":
            flash("Acceso denegado: no cuentas con privilegios de administrador.", "danger")
            return redirect(url_for("panel_cliente"))
        return vista(*args, **kwargs)

    return envuelta


# --- RUTAS PÚBLICAS Y AUTENTICACIÓN ---
@app.route("/")
def inicio():
    if "usuario_id" in session:
        if session.get("usuario_rol") == "administrador":
            return redirect(url_for("panel_admin"))
        return redirect(url_for("panel_cliente"))
    # Portada pública: muestra paquetes de la base de datos si hay conexión
    paquetes = []
    try:
        db = obtener_db()
        paquetes = db.consultar("SELECT * FROM paquetes WHERE cupos > 0 ORDER BY fecha_inicio ASC LIMIT 6")
        for p in paquetes:
            asociados = db.consultar(
                """
                SELECT d.nombre, d.ubicacion FROM destinos d
                INNER JOIN paquete_destinos pd ON d.id_destino = pd.id_destino
                WHERE pd.id_paquete = %s
                """,
                (p["id_paquete"],),
            )
            p["destinos_lista"] = asociados
    except Exception:
        paquetes = []
    return render_template("inicio.html", paquetes=paquetes)


@app.route("/login", methods=["GET", "POST"])
def login():
    if "usuario_id" in session:
        return redirect(url_for("inicio"))

    ahora = time.time()
    bloqueo_hasta = session.get("bloqueo_hasta", 0)
    segundos_restantes = max(0, int(bloqueo_hasta - ahora))

    if request.method == "POST":
        if segundos_restantes > 0:
            flash(
                f"Acceso temporalmente bloqueado por seguridad. Espera {segundos_restantes} segundos.",
                "danger",
            )
            return render_template("login.html", segundos_bloqueo=segundos_restantes)

        db = obtener_db()
        intentos = session.get("intentos_login", 0)

        try:
            email = validar_email(request.form.get("email", ""))
            password = request.form.get("password", "")
            if not password:
                raise ValueError("Debes ingresar tu contraseña.")

            usuario = Usuario.iniciar_sesion(email, db)

            if usuario is None or not verificar_password(password, usuario.password_hash):
                intentos += 1
                session["intentos_login"] = intentos
                if intentos >= MAX_INTENTOS_LOGIN:
                    session["bloqueo_hasta"] = time.time() + SEGUNDOS_BLOQUEO
                    session["intentos_login"] = 0
                    flash(
                        f"Bloqueo de seguridad activado tras {MAX_INTENTOS_LOGIN} intentos fallidos. "
                        f"Intenta nuevamente en {SEGUNDOS_BLOQUEO} segundos.",
                        "danger",
                    )
                    return render_template("login.html", segundos_bloqueo=SEGUNDOS_BLOQUEO)

                restantes = MAX_INTENTOS_LOGIN - intentos
                flash(f"Credenciales inválidas. Intentos restantes: {restantes}.", "danger")
                return render_template("login.html", segundos_bloqueo=0)

            session.pop("intentos_login", None)
            session.pop("bloqueo_hasta", None)
            session["usuario_id"] = usuario.id_usuario
            session["usuario_nombre"] = usuario.nombre
            session["usuario_email"] = usuario.email
            session["usuario_rol"] = usuario.rol
            session["usuario_nivel"] = getattr(usuario, "nivel_acceso", None)

            flash(f"Bienvenido/a, {usuario.nombre}.", "success")
            if isinstance(usuario, Administrador):
                return redirect(url_for("panel_admin"))
            return redirect(url_for("panel_cliente"))

        except (ValueError, RuntimeError) as e:
            flash(str(e), "danger")

    return render_template("login.html", segundos_bloqueo=segundos_restantes)


@app.route("/registro", methods=["POST"])
def registro():
    db = obtener_db()
    try:
        nombre = validar_no_vacio(request.form.get("nombre", ""), "Nombre completo")
        email = validar_email(request.form.get("email", ""))
        preferencias = request.form.get("preferencias", "").strip() or "General"
        clave1 = request.form.get("password", "")
        clave2 = request.form.get("confirmar_password", "")

        if clave1 != clave2:
            raise ValueError("Las contraseñas ingresadas no coinciden.")

        password_hash = encriptar_password(clave1)
        nuevo_cliente = Cliente(
            nombre=nombre,
            email=email,
            password_hash=password_hash,
            preferencias=preferencias,
        )
        nuevo_cliente.registrar(db)
        flash("Cuenta creada exitosamente. Ya puedes iniciar sesión.", "success")
    except (ValueError, RuntimeError) as e:
        flash(str(e), "danger")

    return redirect(url_for("login", tab="registro"))


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("login"))


# --- PORTAL CLIENTE ---
@app.route("/cliente")
@login_requerido
def panel_cliente():
    if session.get("usuario_rol") == "administrador":
        return redirect(url_for("panel_admin"))

    db = obtener_db()
    destinos = db.consultar("SELECT * FROM destinos ORDER BY nombre ASC")
    paquetes = db.consultar("SELECT * FROM paquetes WHERE cupos > 0 ORDER BY fecha_inicio ASC")

    for p in paquetes:
        asociados = db.consultar(
            """
            SELECT d.nombre, d.ubicacion FROM destinos d
            INNER JOIN paquete_destinos pd ON d.id_destino = pd.id_destino
            WHERE pd.id_paquete = %s
            """,
            (p["id_paquete"],),
        )
        p["destinos_lista"] = asociados

    mis_reservas = Reserva.listar_por_usuario(session["usuario_id"], db)

    return render_template(
        "cliente.html",
        destinos=destinos,
        paquetes=paquetes,
        mis_reservas=mis_reservas,
    )


@app.route("/cliente/reservar", methods=["POST"])
@login_requerido
def reservar_paquete():
    db = obtener_db()
    try:
        id_paquete = validar_entero_positivo(request.form.get("id_paquete", ""), "Paquete")
        personas = validar_entero_positivo(
            request.form.get("cantidad_personas", ""), "Cantidad de personas"
        )

        reserva = Reserva(
            id_usuario=session["usuario_id"],
            id_paquete=id_paquete,
            cantidad_personas=personas,
        )
        id_res = reserva.crear_reserva(db)
        flash(
            f"Reserva #{id_res} confirmada exitosamente por ${reserva.monto_total:,.0f}.",
            "success",
        )
    except (ValueError, RuntimeError) as e:
        flash(str(e), "danger")

    return redirect(url_for("panel_cliente"))


@app.route("/cliente/cancelar/<int:id_reserva>", methods=["POST"])
@login_requerido
def cancelar_reserva_cliente(id_reserva: int):
    db = obtener_db()
    try:
        Reserva.cancelar_reserva(id_reserva, session["usuario_id"], db)
        flash(f"Reserva #{id_reserva} cancelada y cupos restaurados.", "info")
    except (ValueError, RuntimeError) as e:
        flash(str(e), "danger")

    return redirect(url_for("panel_cliente"))


# --- PANEL ADMINISTRADOR ---
@app.route("/admin")
@admin_requerido
def panel_admin():
    db = obtener_db()
    destinos = db.consultar("SELECT * FROM destinos ORDER BY id_destino ASC")
    paquetes = db.consultar("SELECT * FROM paquetes ORDER BY id_paquete ASC")

    for p in paquetes:
        asociados = db.consultar(
            """
            SELECT d.nombre FROM destinos d
            INNER JOIN paquete_destinos pd ON d.id_destino = pd.id_destino
            WHERE pd.id_paquete = %s
            """,
            (p["id_paquete"],),
        )
        p["destinos_nombres"] = [x["nombre"] for x in asociados]

    reservas = Reserva.listar_todas(db)
    usuarios = Administrador.listar_usuarios(db)

    ingresos_confirmados = sum(
        float(r["monto_total"]) for r in reservas if r["estado"] == "confirmada"
    )
    reservas_activas = sum(1 for r in reservas if r["estado"] == "confirmada")
    cupos_totales = sum(int(p["cupos"]) for p in paquetes)

    kpis = {
        "ingresos": ingresos_confirmados,
        "reservas_activas": reservas_activas,
        "cupos_totales": cupos_totales,
        "total_usuarios": len(usuarios),
    }

    return render_template(
        "admin.html",
        destinos=destinos,
        paquetes=paquetes,
        reservas=reservas,
        usuarios=usuarios,
        kpis=kpis,
        email_principal=EMAIL_ADMIN_PRINCIPAL,
    )


@app.route("/admin/destinos/crear", methods=["POST"])
@admin_requerido
def admin_crear_destino():
    db = obtener_db()
    try:
        nombre = validar_no_vacio(request.form.get("nombre", ""), "Nombre del destino")
        ubicacion = validar_no_vacio(request.form.get("ubicacion", ""), "Ubicación")
        descripcion = request.form.get("descripcion", "").strip()
        costo = validar_monto_positivo(request.form.get("costo", ""), "Costo por persona")

        db.ejecutar(
            "INSERT INTO destinos (nombre, ubicacion, descripcion, costo) VALUES (%s, %s, %s, %s)",
            (nombre, ubicacion, descripcion, costo),
        )
        flash(f"Destino '{nombre}' creado correctamente.", "success")
    except (ValueError, RuntimeError) as e:
        flash(str(e), "danger")

    return redirect(url_for("panel_admin", tab="destinos"))


@app.route("/admin/destinos/editar/<int:id_destino>", methods=["POST"])
@admin_requerido
def admin_editar_destino(id_destino: int):
    db = obtener_db()
    try:
        nombre = validar_no_vacio(request.form.get("nombre", ""), "Nombre del destino")
        ubicacion = validar_no_vacio(request.form.get("ubicacion", ""), "Ubicación")
        descripcion = request.form.get("descripcion", "").strip()
        costo = validar_monto_positivo(request.form.get("costo", ""), "Costo por persona")

        db.ejecutar(
            "UPDATE destinos SET nombre=%s, ubicacion=%s, descripcion=%s, costo=%s WHERE id_destino=%s",
            (nombre, ubicacion, descripcion, costo, id_destino),
        )
        flash(f"Destino #{id_destino} actualizado.", "success")
    except (ValueError, RuntimeError) as e:
        flash(str(e), "danger")

    return redirect(url_for("panel_admin", tab="destinos"))


@app.route("/admin/destinos/eliminar/<int:id_destino>", methods=["POST"])
@admin_requerido
def admin_eliminar_destino(id_destino: int):
    db = obtener_db()
    try:
        db.ejecutar("DELETE FROM destinos WHERE id_destino=%s", (id_destino,))
        flash(f"Destino #{id_destino} eliminado.", "info")
    except Exception:
        flash("No se puede eliminar un destino que forma parte de un paquete turístico.", "danger")

    return redirect(url_for("panel_admin", tab="destinos"))


@app.route("/admin/paquetes/crear", methods=["POST"])
@admin_requerido
def admin_crear_paquete():
    db = obtener_db()
    try:
        nombre = validar_no_vacio(request.form.get("nombre", ""), "Nombre del paquete")
        f_inicio, f_fin = validar_rango_fechas(
            request.form.get("fecha_inicio", ""),
            request.form.get("fecha_fin", ""),
        )
        cupos = validar_entero_positivo(request.form.get("cupos", ""), "Cupos disponibles")
        ids_raw = request.form.getlist("destinos_ids")

        if not ids_raw:
            raise ValueError("Debes seleccionar al menos un destino para armar el paquete.")

        ids_seleccionados = [validar_entero_positivo(x, "Destino") for x in ids_raw]

        with db.transaccion() as cur:
            formato_in = ",".join(["%s"] * len(ids_seleccionados))
            cur.execute(
                f"SELECT id_destino, costo FROM destinos WHERE id_destino IN ({formato_in})",
                tuple(ids_seleccionados),
            )
            encontrados = cur.fetchall()
            if len(encontrados) != len(set(ids_seleccionados)):
                raise ValueError("Uno o más destinos seleccionados no existen.")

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

        flash(
            f"Paquete '{nombre}' publicado con precio calculado de ${precio_total:,.0f}.",
            "success",
        )
    except (ValueError, RuntimeError) as e:
        flash(str(e), "danger")

    return redirect(url_for("panel_admin", tab="paquetes"))


@app.route("/admin/usuarios/rol/<int:id_usuario>", methods=["POST"])
@admin_requerido
def admin_cambiar_rol(id_usuario: int):
    db = obtener_db()
    try:
        nuevo_rol = request.form.get("nuevo_rol", "").strip()
        admin_actual = Administrador(
            nombre=session["usuario_nombre"],
            email=session["usuario_email"],
            password_hash="",
            nivel_acceso=session.get("usuario_nivel") or "OPERATIVO",
            id_usuario=session["usuario_id"],
        )
        admin_actual.asignar_rol(id_usuario, nuevo_rol, db)
        flash(f"Rol del usuario #{id_usuario} actualizado a {nuevo_rol.upper()}.", "success")
    except (ValueError, RuntimeError) as e:
        flash(str(e), "danger")

    return redirect(url_for("panel_admin", tab="usuarios"))


@app.route("/admin/usuarios/eliminar/<int:id_usuario>", methods=["POST"])
@admin_requerido
def admin_eliminar_usuario(id_usuario: int):
    db = obtener_db()
    try:
        admin_actual = Administrador(
            nombre=session["usuario_nombre"],
            email=session["usuario_email"],
            password_hash="",
            nivel_acceso=session.get("usuario_nivel") or "OPERATIVO",
            id_usuario=session["usuario_id"],
        )
        nombre_borrado = admin_actual.eliminar_usuario(id_usuario, db)
        flash(f"Usuario '{nombre_borrado}' (#{id_usuario}) eliminado del sistema.", "info")
    except (ValueError, RuntimeError) as e:
        flash(str(e), "danger")

    return redirect(url_for("panel_admin", tab="usuarios"))


if __name__ == "__main__":
    inicializar_sistema()
    app.run(debug=True, host="127.0.0.1", port=5000)