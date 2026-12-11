"""Módulo transversal de validación de entradas y sanitización de datos."""

import re
from datetime import date, datetime


def validar_no_vacio(valor: str, nombre_campo: str = "Campo") -> str:
    """Verifica que una cadena no sea nula ni contenga solo espacios en blanco."""
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"El campo '{nombre_campo}' es obligatorio y no puede estar vacío.")
    return valor.strip()


def validar_email(email: str) -> str:
    """Valida formato estándar de correo electrónico y lo normaliza en minúsculas."""
    email_limpio = validar_no_vacio(email, "Correo electrónico").lower()
    patron = r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$"
    if not re.match(patron, email_limpio):
        raise ValueError("Formato de correo electrónico inválido (ejemplo: usuario@dominio.cl).")
    return email_limpio


def validar_rut(rut: str) -> str:
    """Valida formato y dígito verificador de un RUT chileno (módulo 11)."""
    rut_limpio = validar_no_vacio(rut, "RUT").upper().replace(".", "").replace(" ", "")
    if "-" not in rut_limpio and len(rut_limpio) >= 2:
        rut_limpio = f"{rut_limpio[:-1]}-{rut_limpio[-1]}"

    partes = rut_limpio.split("-")
    if len(partes) != 2 or not partes[0].isdigit() or len(partes[1]) != 1:
        raise ValueError("Formato de RUT inválido (use formato 12345678-9).")

    cuerpo, dv_ingresado = partes[0], partes[1]
    if len(cuerpo) < 7 or len(cuerpo) > 8:
        raise ValueError("El RUT debe tener entre 7 y 8 dígitos antes del guion.")

    suma = 0
    multiplicador = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplicador
        multiplicador = 2 if multiplicador == 7 else multiplicador + 1

    resto = 11 - (suma % 11)
    if resto == 11:
        dv_calculado = "0"
    elif resto == 10:
        dv_calculado = "K"
    else:
        dv_calculado = str(resto)

    if dv_ingresado != dv_calculado:
        raise ValueError("El dígito verificador del RUT no es válido.")

    return f"{int(cuerpo)}-{dv_calculado}"


def validar_fecha(fecha_str: str, permitir_pasada: bool = False) -> date:
    """Valida una fecha en formato YYYY-MM-DD y opcionalmente impide fechas pasadas."""
    texto = validar_no_vacio(fecha_str, "Fecha")
    try:
        fecha_obj = datetime.strptime(texto, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Formato de fecha inválido. Use AAAA-MM-DD (ejemplo: 2027-01-15).")

    if not permitir_pasada and fecha_obj < date.today():
        raise ValueError("La fecha no puede ser anterior al día de hoy.")

    return fecha_obj


def validar_rango_fechas(fecha_inicio_str: str, fecha_fin_str: str) -> tuple[date, date]:
    """Valida que ambas fechas sean válidas y que fecha_fin >= fecha_inicio."""
    inicio = validar_fecha(fecha_inicio_str, permitir_pasada=False)
    fin = validar_fecha(fecha_fin_str, permitir_pasada=False)
    if fin < inicio:
        raise ValueError("La fecha de término no puede ser anterior a la fecha de inicio.")
    return inicio, fin


def validar_monto_positivo(valor, nombre_campo: str = "Monto") -> float:
    """Convierte a float y verifica que sea estrictamente mayor a cero."""
    try:
        monto = float(str(valor).strip().replace(",", "."))
    except (ValueError, TypeError):
        raise ValueError(f"El campo '{nombre_campo}' debe ser un número válido.")

    if monto <= 0:
        raise ValueError(f"El campo '{nombre_campo}' debe ser mayor a 0.")
    return round(monto, 2)


def validar_entero_positivo(valor, nombre_campo: str = "Cantidad", permitir_cero: bool = False) -> int:
    """Convierte a int y verifica que cumpla el mínimo permitido."""
    try:
        numero = int(str(valor).strip())
    except (ValueError, TypeError):
        raise ValueError(f"El campo '{nombre_campo}' debe ser un número entero.")

    if permitir_cero and numero < 0:
        raise ValueError(f"El campo '{nombre_campo}' no puede ser negativo.")
    if not permitir_cero and numero <= 0:
        raise ValueError(f"El campo '{nombre_campo}' debe ser mayor a 0.")
    return numero