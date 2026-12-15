from database.conexion import obtener_conexion

class Destino:
    def __init__(self, id_destino, nombre, ubicacion, descripcion, costo):
        self.__id = id_destino
        self.__nombre = nombre
        self.__ubicacion = ubicacion
        self.__descripcion = descripcion
        self.__costo = costo

    #GETTERS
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

    #CRUD

    def crear(self):
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        sql = """
        INSERT INTO destinos
        (nombre, ubicacion, descripcion, costo)
        VALUES (?,?,?,?)
        """

        cursor.execute(sql, (
            self.__nombre,
            self.__ubicacion,
            self.__descripcion,
            self.__costo
        ))

        conexion.commit()
        conexion.close()

    @staticmethod
    def listar_todos():
        conexion = obtener_conexion()
        cursor = conexion.cursor()

        cursor.execute("SELECT * FROM destinos")
        datos = cursor.fetchall()
        conexion.close()
        return datos

    def modificar(self):
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        sql = """
        UPDATE destinos
        SET nombre=?,
            ubicacion=?,
            descripcion=?,
            costo=?
        WHERE id=? 
        """
        cursor.execute(sql,(
            self.__nombre,
            self.__ubicacion,
            self.__descripcion,
            self.__costo,
            self.__id
        ))

        conexion.commit()
        conexion.close()

    def eliminar(self):

        conexion = obtener_conexion()
        cursor = conexion.cursor()

        cursor.execute(
            "DELETE FROM destinos WHERE id=?",
            (self.__id,)
        )

        conexion.commit()
        conexion.close()
        