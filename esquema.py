"""Contrato de salida: se envía al modelo y se vuelve a validar en el código."""
NC = "no consta"


def _campo(patron):
    return {"type": "string", "pattern": rf"^({patron}|{NC})$"}


MONTO = r"\d+(\.\d{1,2})?"
CAMPOS = {
    "ruc_emisor": _campo(r"\d{13}"),
    "razon_social_emisor": {"type": "string", "minLength": 1, "maxLength": 300},
    "numero_factura": _campo(r"\d{3}-\d{3}-\d{9}"),
    "fecha_emision": _campo(r"\d{2}/\d{2}/\d{4}"),
    "identificacion_comprador": _campo(r"\d{10}|\d{13}"),
    "clave_acceso": _campo(r"\d{49}"),
    "subtotal_sin_impuestos": _campo(MONTO),
    "iva": _campo(MONTO),
    "otros_valores": _campo(MONTO),
    "total": _campo(MONTO),
}
ESQUEMA = {"type": "object", "properties": CAMPOS, "required": list(CAMPOS),
           "additionalProperties": False}
# Gemini admite solo un subconjunto de JSON Schema: se le envían tipos;
# los patrones se exigen en el código (ESQUEMA).
ESQUEMA_MODELO = {**ESQUEMA, "properties": {c: {"type": "string"} for c in CAMPOS}}
