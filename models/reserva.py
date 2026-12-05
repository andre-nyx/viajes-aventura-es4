"""Módulo de gestión transaccional de reservas según Diagrama de Clases UML."""

from mysql.connector import Error
from database.conexion import ConexionDB


class Reserva:
    """Gestiona las reservas de paquetes turísticos realizadas por clientes."""

    def __init__(self, id_usuario: int, id_paquete: int, cantidad_personas: int,
                 monto_total: float = 0.0, estado: str = "confirmada",
                 id_reserva: int = None, fecha_reserva=None):
        self.__id_reserva = id_reserva
        self.__id_usuario = id_usuario
        self.__id_paquete = id_paquete
        self.__estado = estado
        self.__fecha_reserva = fecha_reserva
        self.__cantidad_personas = cantidad_personas
        self.__monto_total = monto_total

    @property
    def id_reserva(self):
        return self.__id_reserva

    @property
    def id_usuario(self):
        return self.__id_usuario

    @property
    def id_paquete(self):
        return self.__id_paquete

    @property
    def estado(self):
        return self.__estado

    @property
    def cantidad_personas(self):
        return self.__cantidad_personas

    @property
    def monto_total(self):
        return self.__monto_total

    def crear_reserva(self, conexion: ConexionDB = None) -> int:
        """
        Verifica cupos suficientes, calcula monto_total, registra la reserva
        y descuenta los cupos usando una transacción atómica.
        """
        if self.__cantidad_personas <= 0:
            raise ValueError("La cantidad de personas debe ser mayor a cero.")

        db = conexion or ConexionDB()
        try:
            with db.transaccion() as cur:
                cur.execute(
                    "SELECT cupos, precio_total, nombre FROM paquetes WHERE id_paquete = %s FOR UPDATE",
                    (self.__id_paquete,),
                )
                paquete = cur.fetchone()

                if not paquete:
                    raise ValueError("El paquete turístico seleccionado no existe.")

                if paquete["cupos"] < self.__cantidad_personas:
                    raise ValueError(
                        f"Cupos insuficientes para '{paquete['nombre']}'. "
                        f"Disponibles: {paquete['cupos']}."
                    )

                self.__monto_total = float(paquete["precio_total"]) * self.__cantidad_personas

                cur.execute(
                    """
                    INSERT INTO reservas (id_usuario, id_paquete, estado, cantidad_personas, monto_total)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        self.__id_usuario,
                        self.__id_paquete,
                        self.__estado,
                        self.__cantidad_personas,
                        self.__monto_total,
                    ),
                )
                self.__id_reserva = cur.lastrowid

                cur.execute(
                    "UPDATE paquetes SET cupos = cupos - %s WHERE id_paquete = %s",
                    (self.__cantidad_personas, self.__id_paquete),
                )

            return self.__id_reserva
        except ValueError:
            raise
        except Error:
            raise RuntimeError("Error interno al procesar la reserva en MySQL.")
        finally:
            if conexion is None:
                db.cerrar()

    @staticmethod
    def listar_por_usuario(id_usuario: int, conexion: ConexionDB = None) -> list:
        """Retorna el historial de reservas de un cliente específico (método UML)."""
        db = conexion or ConexionDB()
        sql = """
            SELECT
                r.id_reserva,
                p.nombre AS nombre_paquete,
                p.fecha_inicio,
                p.fecha_fin,
                r.cantidad_personas,
                r.monto_total,
                r.fecha_reserva,
                r.estado
            FROM reservas r
            INNER JOIN paquetes p ON r.id_paquete = p.id_paquete
            WHERE r.id_usuario = %s
            ORDER BY r.fecha_reserva DESC
        """
        try:
            return db.consultar(sql, (id_usuario,))
        except Error:
            raise RuntimeError("Error al consultar el historial de reservas.")
        finally:
            if conexion is None:
                db.cerrar()

    @staticmethod
    def cancelar_reserva(id_reserva: int, id_usuario: int, conexion: ConexionDB = None) -> bool:
        """Cancela una reserva activa del cliente y devuelve los cupos al paquete (método UML)."""
        db = conexion or ConexionDB()
        try:
            with db.transaccion() as cur:
                cur.execute(
                    """
                    SELECT id_paquete, cantidad_personas, estado
                    FROM reservas
                    WHERE id_reserva = %s AND id_usuario = %s
                    FOR UPDATE
                    """,
                    (id_reserva, id_usuario),
                )
                reserva = cur.fetchone()

                if not reserva:
                    raise ValueError("La reserva no existe o no pertenece a tu cuenta.")

                if reserva["estado"] == "cancelada":
                    raise ValueError("Esta reserva ya se encuentra cancelada.")

                cur.execute(
                    "UPDATE reservas SET estado = 'cancelada' WHERE id_reserva = %s",
                    (id_reserva,),
                )
                cur.execute(
                    "UPDATE paquetes SET cupos = cupos + %s WHERE id_paquete = %s",
                    (reserva["cantidad_personas"], reserva["id_paquete"]),
                )

            return True
        except ValueError:
            raise
        except Error:
            raise RuntimeError("Error interno al cancelar la reserva.")
        finally:
            if conexion is None:
                db.cerrar()

    @staticmethod
    def listar_todas(conexion: ConexionDB = None) -> list:
        """Permite al Administrador visualizar todas las reservas del sistema."""
        db = conexion or ConexionDB()
        sql = """
            SELECT
                r.id_reserva,
                u.nombre AS nombre_cliente,
                u.email AS email_cliente,
                p.nombre AS nombre_paquete,
                r.cantidad_personas,
                r.monto_total,
                r.fecha_reserva,
                r.estado
            FROM reservas r
            INNER JOIN usuarios u ON r.id_usuario = u.id_usuario
            INNER JOIN paquetes p ON r.id_paquete = p.id_paquete
            ORDER BY r.fecha_reserva DESC
        """
        try:
            return db.consultar(sql)
        except Error:
            raise RuntimeError("Error al listar las reservas generales.")
        finally:
            if conexion is None:
                db.cerrar()