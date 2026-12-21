"""Verificación externa: reglas deterministas, sin modelo."""
import re
from datetime import datetime
from decimal import Decimal

from esquema import NC


def digito_modulo11(cadena48: str) -> int:
    """Dígito verificador de la clave de acceso (módulo 11, pesos 2..7 de derecha a izquierda)."""
    suma = sum(int(d) * (2 + i % 6) for i, d in enumerate(reversed(cadena48)))
    r = 11 - suma % 11
    return {11: 0, 10: 1}.get(r, r)


def _montos_del_texto(texto: str) -> set:
    halladas = set()
    for m in re.findall(r"\d[\d.,]*\d|\d", texto):
        # 1.250,50 y 1,250.50 -> 1250.50
        if re.search(r"[.,]\d{1,2}$", m):
            entero, dec = re.split(r"[.,](?=\d{1,2}$)", m)
            m = re.sub(r"[.,]", "", entero) + "." + dec
        else:
            m = re.sub(r"[.,]", "", m)
        halladas.add(Decimal(m))
    return halladas


def verificar(datos: dict, texto: str) -> list:
    """Devuelve la lista de alertas. Lista vacía = factura consistente."""
    alertas = []
    plano = re.sub(r"\s+", " ", texto).lower()
    montos = _montos_del_texto(texto)

    # 1. Fidelidad: cada valor extraído debe existir en la fuente
    for campo in ("ruc_emisor", "razon_social_emisor", "numero_factura",
                  "fecha_emision", "identificacion_comprador", "clave_acceso"):
        v = datos[campo]
        if v != NC and re.sub(r"\s+", " ", v).lower() not in plano:
            alertas.append(f"{campo}: el valor no aparece en el documento")
    nombres_montos = ("subtotal_sin_impuestos", "iva", "otros_valores", "total")
    for campo in nombres_montos:
        if datos[campo] != NC and Decimal(datos[campo]) not in montos:
            alertas.append(f"{campo}: el monto no aparece en el documento")

    # 2. Aritmética
    sub, iva, otros, total = (datos[c] for c in nombres_montos)
    if NC not in (sub, iva, total):
        esperado = Decimal(sub) + Decimal(iva) + Decimal(otros if otros != NC else "0")
        if abs(esperado - Decimal(total)) > Decimal("0.01"):
            alertas.append(f"total: subtotal+IVA+otros = {esperado}, pero la factura dice {total}")

    # 3. Fecha y RUC
    fecha = datos["fecha_emision"]
    if fecha != NC:
        try:
            datetime.strptime(fecha, "%d/%m/%Y")
        except ValueError:
            alertas.append("fecha_emision: fecha inexistente")
    ruc = datos["ruc_emisor"]
    if ruc != NC and (ruc[:2] not in {f"{i:02d}" for i in (*range(1, 25), 30)} or ruc[-3:] == "000"):
        alertas.append("ruc_emisor: provincia o establecimiento inválido")

    # 4. Clave de acceso: segunda vía independiente para fecha, RUC y número
    clave = datos["clave_acceso"]
    if clave != NC:
        if digito_modulo11(clave[:48]) != int(clave[48]):
            alertas.append("clave_acceso: dígito verificador incorrecto")
        if fecha != NC and clave[:8] != fecha.replace("/", ""):
            alertas.append("fecha_emision: no coincide con la clave de acceso")
        if ruc != NC and clave[10:23] != ruc:
            alertas.append("ruc_emisor: no coincide con la clave de acceso")
        num = datos["numero_factura"]
        if num != NC and clave[24:39] != num.replace("-", ""):
            alertas.append("numero_factura: no coincide con la clave de acceso")
    return alertas
