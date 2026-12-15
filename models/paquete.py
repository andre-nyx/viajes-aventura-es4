from decimal import Decimal
from datetime import date

from database.conexion import ConexionDB


class PaqueteTuristico:

    def __init__(
        self,
        id_paquete=None,
        nombre="",
        fecha_inicio=None,
        fecha_fin=None,
        cupos=0
    ):
        self.__id = id_paquete
        self.__nombre = nombre
        self.__fecha_inicio = fecha_inicio
        self.__fecha_fin = fecha_fin
        self.__cupos = cupos
        self.__destinos = []

    @property
    def id(self):
        return self.__id

    @property
    def nombre(self):
        return self.__nombre

    @nombre.setter
    def nombre(self, nuevo_nombre):
        if nuevo_nombre and nuevo_nombre.strip():
            self.__nombre = nuevo_nombre.strip()

    @property
    def fecha_inicio(self):
        return self.__fecha_inicio

    @property
    def fecha_fin(self):
        return self.__fecha_fin

    @property
    def cupos(self):
        return self.__cupos

    @property
    def destinos(self):
        return list(self.__destinos)

    def agregar_destinos(self, destino):
        if destino is None:
            raise ValueError("El destino no puede ser nulo.")

        if any(
            d.get_id() == destino.get_id()
            for d in self.__destinos
        ):
            raise ValueError("El destino ya fue agregado.")

        self.__destinos.append(destino)

    def agregar_destino(self, destino):
        self.agregar_destinos(destino)


    def quitar_destino(self, destino_id):
        for i, destino in enumerate(self.__destinos):
            if destino.get_id() == destino_id:
                return self.__destinos.pop(i)

        return None

    def verificar_disponibilidad(self):
        return self.__cupos > 0

    def calcular_costo_total(self):
        total = Decimal("0.00")

        for destino in self.__destinos:
            total += Decimal(str(destino.get_costo()))

        return total

    def reserva(self):
        if self.verificar_disponibilidad():
            self.__cupos -= 1
            return True

        return False

    def guardar(self):
        if self.__id is not None:
            raise ValueError("El paquete ya tiene un ID.")

        if not self.__nombre or not self.__nombre.strip():
            raise ValueError("El nombre es obligatorio.")

        if self.__cupos < 0:
            raise ValueError("Los cupos no pueden ser negativos.")

        if not self.__fecha_inicio or not self.__fecha_fin:
            raise ValueError("Las fechas son obligatorias.")

        inicio = date.fromisoformat(str(self.__fecha_inicio))
        fin = date.fromisoformat(str(self.__fecha_fin))

        if fin < inicio:
            raise ValueError(
                "La fecha final no puede ser anterior al inicio."
            )

        if not self.__destinos:
            raise ValueError(
                "Debes agregar destinos al paquete."
            )

        ids = [
            destino.get_id()
            for destino in self.__destinos
        ]

        if any(id_destino is None for id_destino in ids):
            raise ValueError(
                "Los destinos deben existir en MySQL."
            )

        db = ConexionDB()

        try:
            with db.transaccion() as cursor:

                total = Decimal("0.00")

                for id_destino in ids:
                    cursor.execute(
                        """
                        SELECT costo
                        FROM destinos
                        WHERE id_destino = %s
                        """,
                        (id_destino,)
                    )

                    registro = cursor.fetchone()

                    if registro is None:
                        raise ValueError(
                            f"El destino {id_destino} no existe."
                        )

                    total += registro["costo"]

                cursor.execute(
                    """
                    INSERT INTO paquetes
                    (
                        nombre,
                        fecha_inicio,
                        fecha_fin,
                        cupos,
                        precio_total
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        self.__nombre,
                        inicio,
                        fin,
                        self.__cupos,
                        total
                    )
                )

                nuevo_id = cursor.lastrowid

                # Guardar la relación con los destinos
                for id_destino in ids:
                    cursor.execute(
                        """
                        INSERT INTO paquete_destinos
                        (id_paquete, id_destino)
                        VALUES (%s, %s)
                        """,
                        (nuevo_id, id_destino)
                    )

            self.__id = nuevo_id

            return nuevo_id

        finally:
            db.cerrar()

    @staticmethod
    def listar_todos():
        db = ConexionDB()

        try:
            return db.consultar(
                """
                SELECT *
                FROM paquetes
                ORDER BY id_paquete
                """
            )

        finally:
            db.cerrar()

    # RESUMEN PARA LA INTERFAZ

    def resumen_interfaz(self):
        return {
            "id": self.__id,
            "nombre": self.__nombre,
            "fecha_inicio": self.__fecha_inicio,
            "fecha_fin": self.__fecha_fin,
            "cupos": self.__cupos,
            "disponible": self.verificar_disponibilidad(),
            "costo_total": self.calcular_costo_total(),
            "destinos": [
                destino.get_nombre()
                for destino in self.__destinos
            ]
        }

    def __str__(self):
        return (
            f"[{self.__id}] {self.__nombre} "
            f"({self.__fecha_inicio} - {self.__fecha_fin}) | "
            f"Cupos: {self.__cupos} | "
            f"Total: ${self.calcular_costo_total()}"
        )


def eliminar_destino(destinos, destino_id, paquetes=None):

    for i, destino in enumerate(destinos):

        if destino.get_id() == destino_id:

            if paquetes:
                en_uso = any(
                    destino in paquete.destinos
                    for paquete in paquetes
                )

                if en_uso:
                    return (
                        False,
                        "El destino pertenece a un paquete."
                    )

            destinos.pop(i)

            return True, "Destino eliminado correctamente."

    return False, "Destino no encontrado."


def crear_paquete_turistico(
    id_paquete,
    nombre,
    fecha_inicio,
    fecha_fin,
    cupos,
    destinos_seleccionados=None,
    paquetes=None
):

    if cupos < 0:
        raise ValueError("Los cupos no pueden ser negativos.")

    paquete = PaqueteTuristico(
        id_paquete,
        nombre,
        fecha_inicio,
        fecha_fin,
        cupos
    )

    if destinos_seleccionados:
        for destino in destinos_seleccionados:
            paquete.agregar_destinos(destino)

    if paquetes is not None:
        paquetes.append(paquete)

    return paquete


def mostrar_paquetes_en_interfaz(paquetes):

    if not paquetes:
        print("No hay paquetes turísticos registrados.")
        return []

    datos = [
        paquete.resumen_interfaz()
        for paquete in paquetes
    ]

    for item in datos:
        print(item)

    return datos


def crear_paquetes_ejemplo():

    from models.destino import Destino

    # Recuperar destinos desde MySQL
    registros = Destino.listar_todos()

    destinos = {
        r["id_destino"]: Destino(
            id_destino=r["id_destino"],
            nombre=r["nombre"],
            ubicacion=r["ubicacion"],
            descripcion=r["descripcion"],
            costo=r["costo"]
        )
        for r in registros
    }

    paquetes_nuevos = [
        {
            "nombre": "Patagonia Extrema",
            "inicio": "2027-02-05",
            "fin": "2027-02-15",
            "cupos": 20,
            "destinos": [2, 7, 9]
        },
        {
            "nombre": "Escapada por Atacama",
            "inicio": "2027-03-10",
            "fin": "2027-03-17",
            "cupos": 15,
            "destinos": [3, 8, 10]
        },
        {
            "nombre": "Naturaleza y Montañas",
            "inicio": "2027-04-05",
            "fin": "2027-04-12",
            "cupos": 12,
            "destinos": [6, 2]
        },
        {
            "nombre": "Cultura y Tradiciones",
            "inicio": "2027-05-10",
            "fin": "2027-05-20",
            "cupos": 10,
            "destinos": [5, 7]
        }
    ]

    existentes = {
        p["nombre"]
        for p in PaqueteTuristico.listar_todos()
    }

    # Comprobar que todos los destinos necesarios existan
    for datos in paquetes_nuevos:
        if datos["nombre"] in existentes:
            continue

        for id_destino in datos["destinos"]:
            if id_destino not in destinos:
                raise ValueError(
                    f"No existe el destino con ID {id_destino}."
                )

    # Crear y guardar paquetes
    for datos in paquetes_nuevos:

        if datos["nombre"] in existentes:
            print("Ya existe:", datos["nombre"])
            continue

        paquete = PaqueteTuristico(
            nombre=datos["nombre"],
            fecha_inicio=datos["inicio"],
            fecha_fin=datos["fin"],
            cupos=datos["cupos"]
        )

        for id_destino in datos["destinos"]:
            paquete.agregar_destinos(
                destinos[id_destino]
            )

        nuevo_id = paquete.guardar()

        print("-----------------------------")
        print("Paquete creado:", paquete.nombre)
        print("ID:", nuevo_id)
        print("Costo:", paquete.calcular_costo_total())
        print(
            "Disponibilidad:",
            paquete.verificar_disponibilidad()
        )

    print("-----------------------------")
    print(
        "TOTAL DE PAQUETES:",
        len(PaqueteTuristico.listar_todos())
    )


# EJECUTAR SOLO CUANDO SE LLAMA DIRECTAMENTE AL MODULO

if __name__ == "__main__":
    crear_paquetes_ejemplo()