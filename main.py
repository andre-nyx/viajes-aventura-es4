from models.destino import Destino
from models.paquete import PaqueteTuristico


def main():

    destino1 = Destino(
        nombre="San Pedro de Atacama",
        ubicacion="Chile",
        descripcion="Turismo aventura",
        costo=150000
    )

    destino2 = Destino(
        nombre="Torres del Paine",
        ubicacion="Chile",
        descripcion="Parque Nacional",
        costo=250000
    )

    paquete = PaqueteTuristico(
        1,
        "Aventura Chile",
        "2027-01-10",
        "2027-01-20",
        20
    )

    paquete.agregar_destino(destino1)
    paquete.agregar_destino(destino2)

    print("Disponibilidad:", paquete.verificar_disponibilidad())
    print("Costo total:", paquete.calcular_costo_total())


if __name__ == "__main__":
    main()