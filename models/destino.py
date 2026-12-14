from database.conexion import ConexionDB

class Destino:

    def __init__(self, id_destino=None, nombre="",
                 ubicacion="", descripcion="", costo=0):

        # Atributos privados
        self.__id = id_destino
        self.__nombre = nombre
        self.__ubicacion = ubicacion
        self.__descripcion = descripcion
        self.__costo = costo

    # GETTERS

    def get_id(self):
        return self.__id

    def get_nombre(self):
        return self.__nombre

    def get_ubicacion(self):
        return self.__ubicacion

    def get_descripcion(self):
        return self.__descripcion

    def get_costo(self):
        return self.__costo

    # CREAR DESTINO
    def crear(self):

        db = ConexionDB()

        try:
            sql = """
            INSERT INTO destinos
            (nombre, ubicacion, descripcion, costo)
            VALUES (%s, %s, %s, %s)
            """

            nuevo_id = db.ejecutar(
                sql,
                (
                    self.__nombre,
                    self.__ubicacion,
                    self.__descripcion,
                    self.__costo
                )
            )

            self.__id = nuevo_id

            return nuevo_id

        finally:
            db.cerrar()

    # LISTA DESTINOS
    @staticmethod
    def listar_todos():

        db = ConexionDB()

        try:
            sql = "SELECT * FROM destinos"

            return db.consultar(sql)

        finally:
            db.cerrar()

    # MODIFICAR DESTINO
    def modificar(self):

        db = ConexionDB()

        try:
            sql = """
            UPDATE destinos
            SET nombre=%s,
                ubicacion=%s,
                descripcion=%s,
                costo=%s
            WHERE id_destino=%s
            """

            db.ejecutar(
                sql,
                (
                    self.__nombre,
                    self.__ubicacion,
                    self.__descripcion,
                    self.__costo,
                    self.__id
                )
            )

        finally:
            db.cerrar()

    # ELIMINAR DESTINO
    def eliminar(self):

        db = ConexionDB()

        try:
            sql = """
            DELETE FROM destinos
            WHERE id_destino=%s
            """

            db.ejecutar(sql, (self.__id,))

        finally:
            db.cerrar()