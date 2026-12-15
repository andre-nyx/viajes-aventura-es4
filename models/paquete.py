class PaqueteTuristico:

    def __init__(self, id_paquete, nombre, fecha_inicio, fecha_fin, cupos):
        self.__id = id_paquete
        self.__nombre = nombre
        self.__fecha_inicio = fecha_inicio
        self.__fecha_fin = fecha_fin
        self.__cupos = cupos
        self.__destinos = []

    def agregar_destinos(self, destino):
        self.__destinos.append(destino)

    def verificar_disponibilidad(self):
        return self.__cupos > 0

    def calcular_costo_total(self):
        total = 0
        for  destino in self.__destinos:
            total += destino.get_costo()
        return total

    def reserva(Self):
        if Self.verificar_disponibilidad():
            Self.__cupos -= 1
            return True

        return False