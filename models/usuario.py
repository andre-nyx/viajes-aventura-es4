"""Módulo de usuarios y control de roles mediante POO.
Implementa Abstracción, Encapsulamiento, Herencia y Polimorfismo según UML."""

from abc import ABC, abstractmethod
from mysql.connector import Error
from database.conexion import ConexionDB

EMAIL_ADMIN_PRINCIPAL = "admin@viajesaventura.cl"


class Usuario(ABC):
    """Clase base abstracta alineada al Diagrama de Clases UML."""

    def __init__(self, nombre: str, email: str, password_hash: str,
                 rol: str, id_usuario: int = None, fecha_registro=None):
        self.__id_usuario = id_usuario          # Atributo privado
        self._nombre = nombre                   # Atributo protegido
        self._email = email.strip().lower()     # Atributo protegido
        self.__password_hash = password_hash    # Atributo privado
        self._rol = rol
        self._fecha_registro = fecha_registro

    # --- ENCAPSULAMIENTO ---
    @property
    def id_usuario(self):
        return self.__id_usuario

    @id_usuario.setter
    def id_usuario(self, valor: int):
        if valor is not None and valor <= 0:
            raise ValueError("El ID de usuario debe ser positivo.")
        self.__id_usuario = valor

    @property
    def nombre(self):
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str):
        if not valor or not valor.strip():
            raise ValueError("El nombre no puede estar vacío.")
        self._nombre = valor.strip()

    @property
    def email(self):
        return self._email

    @property
    def password_hash(self):
        return self.__password_hash

    @property
    def rol(self):
        return self._rol

    @property
    def fecha_registro(self):
        return self._fecha_registro

    # --- ABSTRACCIÓN ---
    @abstractmethod
    def mostrar_menu(self) -> list:
        """Retorna las opciones de menú según el tipo de usuario."""
        pass

    @abstractmethod
    def obtener_permisos(self) -> list:
        """Retorna los permisos asociados al rol."""
        pass

    # --- PERSISTENCIA CON ConexionDB ---
    def registrar(self, conexion: ConexionDB = None) -> int:
        """Inserta un nuevo usuario en MySQL mediante consulta parametrizada."""
        db = conexion or ConexionDB()
        preferencias = getattr(self, "preferencias", None)
        nivel_acceso = getattr(self, "nivel_acceso", None)

        sql = """
            INSERT INTO usuarios (nombre, email, password_hash, rol, preferencias, nivel_acceso)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        valores = (
            self._nombre,
            self._email,
            self.__password_hash,
            self._rol,
            preferencias,
            nivel_acceso,
        )
        try:
            self.__id_usuario = db.ejecutar(sql, valores)
            return self.__id_usuario
        except Error as e:
            if e.errno == 1062:
                raise ValueError("El correo electrónico ya se encuentra registrado.")
            raise RuntimeError("No se pudo registrar el usuario en la base de datos.")
        finally:
            if conexion is None:
                db.cerrar()

    @staticmethod
    def iniciar_sesion(email: str, conexion: ConexionDB = None):
        """Busca un usuario por email y devuelve una instancia Cliente o Administrador."""
        db = conexion or ConexionDB()
        sql = "SELECT * FROM usuarios WHERE email = %s"
        try:
            filas = db.consultar(sql, (email.strip().lower(),))
            if not filas:
                return None

            fila = filas[0]
            if fila["rol"] == "administrador":
                return Administrador(
                    nombre=fila["nombre"],
                    email=fila["email"],
                    password_hash=fila["password_hash"],
                    nivel_acceso=fila["nivel_acceso"] or "OPERATIVO",
                    id_usuario=fila["id_usuario"],
                    fecha_registro=fila["fecha_registro"],
                )
            return Cliente(
                nombre=fila["nombre"],
                email=fila["email"],
                password_hash=fila["password_hash"],
                preferencias=fila["preferencias"] or "General",
                id_usuario=fila["id_usuario"],
                fecha_registro=fila["fecha_registro"],
            )
        except Error:
            raise RuntimeError("Error al consultar credenciales en la base de datos.")
        finally:
            if conexion is None:
                db.cerrar()


# --- HERENCIA Y POLIMORFISMO ---
class Cliente(Usuario):
    """Subclase Cliente según Diagrama de Clases UML."""

    def __init__(self, nombre: str, email: str, password_hash: str,
                 preferencias: str = "General", id_usuario: int = None,
                 fecha_registro=None):
        super().__init__(nombre, email, password_hash, "cliente", id_usuario, fecha_registro)
        self.__preferencias = preferencias

    @property
    def preferencias(self):
        return self.__preferencias

    @preferencias.setter
    def preferencias(self, valor: str):
        self.__preferencias = valor.strip() if valor else "General"

    def mostrar_datos(self) -> dict:
        return {
            "id_usuario": self.id_usuario,
            "nombre": self.nombre,
            "email": self.email,
            "preferencias": self.__preferencias,
            "fecha_registro": str(self.fecha_registro),
        }

    def mostrar_menu(self) -> list:
        return [
            "1. Ver destinos disponibles",
            "2. Consultar paquetes turísticos disponibles",
            "3. Reservar paquete turístico",
            "4. Consultar mis reservas",
            "5. Cancelar una reserva",
            "6. Cerrar sesión",
        ]

    def obtener_permisos(self) -> list:
        return [
            "VER_DESTINOS",
            "VER_PAQUETES",
            "CREAR_RESERVA",
            "VER_HISTORIAL_PROPIO",
            "CANCELAR_RESERVA",
        ]


class Administrador(Usuario):
    """Subclase Administrador según Diagrama de Clases UML."""

    def __init__(self, nombre: str, email: str, password_hash: str,
                 nivel_acceso: str = "OPERATIVO", id_usuario: int = None,
                 fecha_registro=None):
        super().__init__(nombre, email, password_hash, "administrador", id_usuario, fecha_registro)
        self.__nivel_acceso = nivel_acceso

    @property
    def nivel_acceso(self):
        return self.__nivel_acceso

    def mostrar_menu(self) -> list:
        return [
            "1. Gestionar destinos (Crear / Listar / Modificar / Eliminar)",
            "2. Gestionar paquetes turísticos (Crear / Listar / Calcular costos)",
            "3. Ver todas las reservas del sistema",
            "4. Gestionar usuarios (Listar / Asignar roles / Eliminar)",
            "5. Cerrar sesión",
        ]

    def obtener_permisos(self) -> list:
        return [
            "CRUD_DESTINOS",
            "CRUD_PAQUETES",
            "VER_TODAS_RESERVAS",
            "GESTIONAR_USUARIOS",
        ]

    @staticmethod
    def listar_usuarios(conexion: ConexionDB = None) -> list:
        """Retorna el listado de todos los usuarios registrados en el sistema."""
        db = conexion or ConexionDB()
        sql = """
            SELECT id_usuario, nombre, email, rol, nivel_acceso, fecha_registro
            FROM usuarios
            ORDER BY id_usuario ASC
        """
        try:
            return db.consultar(sql)
        except Error:
            raise RuntimeError("Error al consultar la lista de usuarios.")
        finally:
            if conexion is None:
                db.cerrar()

    def asignar_rol(self, id_usuario_objetivo: int, nuevo_rol: str,
                    conexion: ConexionDB = None) -> bool:
        """Promueve un trabajador a administrador operativo o lo devuelve a cliente."""
        if nuevo_rol not in ("cliente", "administrador"):
            raise ValueError("Rol inválido. Debe ser 'cliente' o 'administrador'.")

        db = conexion or ConexionDB()
        try:
            filas = db.consultar(
                "SELECT id_usuario, email, nivel_acceso FROM usuarios WHERE id_usuario = %s",
                (id_usuario_objetivo,),
            )
            if not filas:
                raise ValueError(f"No existe ningún usuario con ID {id_usuario_objetivo}.")

            objetivo = filas[0]
            if objetivo["email"] == EMAIL_ADMIN_PRINCIPAL or objetivo["nivel_acceso"] == "PRINCIPAL":
                raise ValueError("BLOQUEADO: No se puede modificar el rol del Administrador Principal.")

            if id_usuario_objetivo == self.id_usuario:
                raise ValueError("BLOQUEADO: No puedes cambiar tu propio rol mientras estás conectado.")

            nivel = "OPERATIVO" if nuevo_rol == "administrador" else None
            db.ejecutar(
                "UPDATE usuarios SET rol = %s, nivel_acceso = %s WHERE id_usuario = %s",
                (nuevo_rol, nivel, id_usuario_objetivo),
            )
            return True
        except ValueError:
            raise
        except Error:
            raise RuntimeError("Error al actualizar el rol del usuario en MySQL.")
        finally:
            if conexion is None:
                db.cerrar()

    def eliminar_usuario(self, id_usuario_objetivo: int, conexion: ConexionDB = None) -> str:
        """
        Elimina un cliente o un trabajador con rol administrador (nivel OPERATIVO).
        Bloquea la eliminación si el objetivo es el Administrador Principal.
        """
        db = conexion or ConexionDB()
        try:
            filas = db.consultar(
                "SELECT id_usuario, nombre, email, rol, nivel_acceso FROM usuarios WHERE id_usuario = %s",
                (id_usuario_objetivo,),
            )
            if not filas:
                raise ValueError(f"No existe ningún usuario con ID {id_usuario_objetivo}.")

            objetivo = filas[0]

            # Bloqueo estricto solo para el Administrador Principal
            if objetivo["email"] == EMAIL_ADMIN_PRINCIPAL or objetivo["nivel_acceso"] == "PRINCIPAL":
                raise ValueError("BLOQUEADO: No está permitido eliminar al Administrador Principal del sistema.")

            # Protección para no borrar la cuenta con la sesión abierta
            if id_usuario_objetivo == self.id_usuario:
                raise ValueError("BLOQUEADO: No puedes eliminar tu propia cuenta mientras tienes la sesión abierta.")

            db.ejecutar("DELETE FROM usuarios WHERE id_usuario = %s", (id_usuario_objetivo,))
            return objetivo["nombre"]

        except ValueError:
            raise
        except Error as e:
            if e.errno == 1451:
                raise ValueError(
                    "No se puede eliminar este usuario porque tiene reservas asociadas en el historial."
                )
            raise RuntimeError("Error interno al eliminar el usuario en MySQL.")
        finally:
            if conexion is None:
                db.cerrar()