"""Módulo de conexión y creación del esquema de la base de datos.
Clase ConexionDB según el Diagrama de Clases UML (conectar / cerrar)."""

import os
from contextlib import contextmanager
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

load_dotenv()  # Lee las credenciales desde el archivo .env


class ConexionDB:
    """Centraliza el acceso a MySQL. Todas las consultas son parametrizadas."""

    def __init__(self):
        # Atributo privado: las credenciales no se exponen fuera de la clase
        self.__config = {
            "host": os.getenv("DB_HOST", "localhost"),
            "port": int(os.getenv("DB_PORT", "3306")),
            "user": os.getenv("DB_USER", "viajes_user"),
            "password": os.getenv("DB_PASSWORD", ""),
            "database": os.getenv("DB_NAME", "viajes_aventura"),
            "charset": "utf8mb4",
            "autocommit": True,
        }
        self.__conexion = None

    # ---------- Métodos del UML ----------
    def conectar(self):
        """Abre la conexión (si no existe) y la devuelve."""
        if self.__conexion is None or not self.__conexion.is_connected():
            try:
                self.__conexion = mysql.connector.connect(**self.__config)
            except Error as e:
                raise ConnectionError(
                    "No se pudo conectar a la base de datos. "
                    "Verifica que MySQL esté iniciado en XAMPP y que el .env sea correcto."
                ) from e
        return self.__conexion

    def cerrar(self):
        """Cierra la conexión si está abierta."""
        if self.__conexion is not None and self.__conexion.is_connected():
            self.__conexion.close()
        self.__conexion = None

    # ---------- Métodos de apoyo (los usan todos los modelos) ----------
    def ejecutar(self, sql, params=()):
        """INSERT / UPDATE / DELETE parametrizado. Devuelve el último id insertado."""
        cursor = self.conectar().cursor()
        try:
            cursor.execute(sql, params)
            return cursor.lastrowid
        finally:
            cursor.close()

    def consultar(self, sql, params=()):
        """SELECT parametrizado. Devuelve una lista de diccionarios."""
        cursor = self.conectar().cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            cursor.close()

    @contextmanager
    def transaccion(self):
        """
        Agrupa varias operaciones en una sola transacción: o se guardan todas
        o no se guarda ninguna (rollback automático si algo falla).
        """
        con = self.conectar()
        con.start_transaction()
        cursor = con.cursor(dictionary=True)
        try:
            yield cursor
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            cursor.close()

    # ---------- Esquema de la base de datos ----------
    def crear_tablas(self):
        """Crea las 5 tablas del sistema si no existen (100% alineadas al UML)."""
        sentencias = (
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id_usuario     INT AUTO_INCREMENT PRIMARY KEY,
                nombre         VARCHAR(100) NOT NULL,
                email          VARCHAR(120) NOT NULL UNIQUE,
                password_hash  VARCHAR(255) NOT NULL,
                rol            ENUM('cliente','administrador') NOT NULL DEFAULT 'cliente',
                preferencias   VARCHAR(255) NULL,
                nivel_acceso   VARCHAR(50)  NULL,
                fecha_registro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB
            """,
            """
            CREATE TABLE IF NOT EXISTS destinos (
                id_destino  INT AUTO_INCREMENT PRIMARY KEY,
                nombre      VARCHAR(100) NOT NULL,
                ubicacion   VARCHAR(150) NOT NULL,
                descripcion TEXT NULL,
                costo       DECIMAL(10,2) NOT NULL CHECK (costo > 0)
            ) ENGINE=InnoDB
            """,
            """
            CREATE TABLE IF NOT EXISTS paquetes (
                id_paquete   INT AUTO_INCREMENT PRIMARY KEY,
                nombre       VARCHAR(100) NOT NULL,
                fecha_inicio DATE NOT NULL,
                fecha_fin    DATE NOT NULL,
                cupos        INT NOT NULL CHECK (cupos >= 0),
                precio_total DECIMAL(12,2) NOT NULL DEFAULT 0,
                CHECK (fecha_fin >= fecha_inicio)
            ) ENGINE=InnoDB
            """,
            """
            CREATE TABLE IF NOT EXISTS paquete_destinos (
                id_paquete INT NOT NULL,
                id_destino INT NOT NULL,
                PRIMARY KEY (id_paquete, id_destino),
                FOREIGN KEY (id_paquete) REFERENCES paquetes(id_paquete)
                    ON DELETE CASCADE,
                FOREIGN KEY (id_destino) REFERENCES destinos(id_destino)
                    ON DELETE RESTRICT
            ) ENGINE=InnoDB
            """,
            """
            CREATE TABLE IF NOT EXISTS reservas (
                id_reserva        INT AUTO_INCREMENT PRIMARY KEY,
                id_usuario        INT NOT NULL,
                id_paquete        INT NOT NULL,
                estado            ENUM('confirmada','cancelada') NOT NULL DEFAULT 'confirmada',
                fecha_reserva     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                cantidad_personas INT NOT NULL CHECK (cantidad_personas > 0),
                monto_total       DECIMAL(12,2) NOT NULL,
                FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario),
                FOREIGN KEY (id_paquete) REFERENCES paquetes(id_paquete)
            ) ENGINE=InnoDB
            """,
        )
        for sql in sentencias:
            self.ejecutar(sql)


if __name__ == "__main__":
    db = ConexionDB()
    db.crear_tablas()
    print("Conexión OK. Tablas en la base de datos:")
    for fila in db.consultar("SHOW TABLES"):
        print(" -", list(fila.values())[0])
    db.cerrar()