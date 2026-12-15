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


class PaqueteTuristico:

    def __init__(self, id_paquete=None, nombre="", fecha_inicio="",
                 fecha_fin="", cupos=0):
        self.__id = id_paquete
        self.__nombre = nombre
        self.__fecha_inicio = fecha_inicio
        self.__fecha_fin = fecha_fin
        self.__cupos = cupos
        self.__destinos = []

    # GETTERS

    def get_id(self):
        return self.__id

    def get_nombre(self):
        return self.__nombre

    def get_fecha_inicio(self):
        return self.__fecha_inicio

    def get_fecha_fin(self):
        return self.__fecha_fin

    def get_cupos(self):
        return self.__cupos

    def get_destinos(self):
        return list(self.__destinos)

    # GESTIÓN DE DESTINOS Y CUPOS

    def agregar_destinos(self, destino):
        if destino is not None:
            self.__destinos.append(destino)

    def quitar_destino(self, destino):
        if destino in self.__destinos:
            self.__destinos.remove(destino)
            return True
        return False

    def verificar_disponibilidad(self):
        return self.__cupos > 0

    def calcular_costo_total(self):
        total = 0
        for destino in self.__destinos:
            total += destino.get_costo()
        return total

    def reserva(self):
        if self.verificar_disponibilidad():
            self.__cupos -= 1
            return True
        return False

    # PERSISTENCIA Y VISUALIZACIÓN

    def crear(self):
        db = ConexionDB()
        try:
            sql = """
            INSERT INTO paquetes_turisticos
            (nombre, fecha_inicio, fecha_fin, cupos)
            VALUES (%s, %s, %s, %s)
            """
            nuevo_id = db.ejecutar(
                sql,
                (
                    self.__nombre,
                    self.__fecha_inicio,
                    self.__fecha_fin,
                    self.__cupos,
                ),
            )
            self.__id = nuevo_id

            for destino in self.__destinos:
                if destino.get_id() is not None:
                    sql_rel = """
                    INSERT INTO paquete_destinos (id_paquete, id_destino)
                    VALUES (%s, %s)
                    """
                    db.ejecutar(sql_rel, (self.__id, destino.get_id()))

            return nuevo_id
        finally:
            db.cerrar()

    @staticmethod
    def listar_todos():
        db = ConexionDB()
        try:
            sql = "SELECT * FROM paquetes_turisticos"
            return db.consultar(sql)
        finally:
            db.cerrar()

    def datos_interfaz(self):
        return {
            "id": self.__id,
            "nombre": self.__nombre,
            "fecha_inicio": self.__fecha_inicio,
            "fecha_fin": self.__fecha_fin,
            "cupos": self.__cupos,
            "disponible": self.verificar_disponibilidad(),
            "costo_total": self.calcular_costo_total(),
            "destinos": [d.get_nombre() for d in self.__destinos],
        }


def mostrar_paquetes_en_interfaz(paquetes):
    if not paquetes:
        print("No hay paquetes turísticos para mostrar.")
        return []

    filas = [p.datos_interfaz() for p in paquetes]
    print("\n--- PAQUETES TURÍSTICOS ---")
    for p in filas:
        estado = "Disponible" if p["disponible"] else "Sin cupos"
        destinos_str = ", ".join(p["destinos"]) if p["destinos"] else "Ninguno"
        print(
            f"ID: {p['id']} | {p['nombre']} | "
            f"{p['fecha_inicio']} -> {p['fecha_fin']} | "
            f"Cupos: {p['cupos']} ({estado}) | "
            f"Total: ${p['costo_total']} | Destinos: {destinos_str}"
        )
    return filas