"""Entrada (PDF) -> validación -> modelo -> validación -> verificación -> registro."""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pdfplumber
from dotenv import load_dotenv
from google import genai
from jsonschema import ValidationError, validate

from esquema import ESQUEMA, ESQUEMA_MODELO
from verificacion import verificar

AQUI = Path(__file__).parent
MODELO = "gemini-3.5-flash-lite"      # versión fijada
NIVEL_RAZONAMIENTO = "minimal"        # familia Gemini 3: thinking_level (no thinking_budget)
MAX_SALIDA = 1024                     # límite explícito (incluye razonamiento)
MAX_BYTES, MAX_CARACTERES, MAX_PAGINAS = 2_000_000, 8_000, 3
BITACORA = AQUI / "resultados" / "bitacora.jsonl"


class ErrorExtraccion(Exception):
    pass


def registrar(**evento):
    BITACORA.parent.mkdir(exist_ok=True)
    evento = {"fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"), **evento}
    with BITACORA.open("a", encoding="utf-8") as f:
        f.write(json.dumps(evento, ensure_ascii=False) + "\n")


def leer_pdf(ruta) -> str:
    """Validación de la entrada: todo esto ocurre ANTES de gastar tokens."""
    ruta = Path(ruta)
    if ruta.suffix.lower() != ".pdf" or not ruta.is_file():
        raise ErrorExtraccion("entrada: se requiere un archivo PDF existente")
    if ruta.stat().st_size > MAX_BYTES:
        raise ErrorExtraccion("entrada: el archivo supera 2 MB")
    try:
        with pdfplumber.open(ruta) as pdf:
            if len(pdf.pages) > MAX_PAGINAS:
                raise ErrorExtraccion("entrada: demasiadas páginas")
            texto = "\n".join(p.extract_text() or "" for p in pdf.pages).strip()
    except ErrorExtraccion:
        raise
    except Exception as e:
        raise ErrorExtraccion(f"entrada: PDF ilegible ({type(e).__name__})")
    if not texto:
        raise ErrorExtraccion("entrada: el PDF no tiene texto (vacío o escaneado)")
    if len(texto) > MAX_CARACTERES:
        raise ErrorExtraccion("entrada: texto demasiado largo para una factura")
    return texto


def crear_cliente():
    load_dotenv(AQUI / ".env")
    if not os.getenv("GEMINI_API_KEY"):
        sys.exit("Falta GEMINI_API_KEY. Copie .env.example a .env y pegue su clave.")
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def llamar(cliente, entrada, sistema, formato=None, max_salida=MAX_SALIDA,
           nivel=NIVEL_RAZONAMIENTO, etiqueta=""):
    """Una llamada. Registra el consumo SIEMPRE, también si llega vacía o truncada."""
    pedido = dict(
        model=MODELO, input=entrada, system_instruction=sistema, store=False,
        generation_config={"max_output_tokens": max_salida, "thinking_level": nivel},
    )
    if formato:
        pedido["response_format"] = {"type": "text", "mime_type": "application/json", "schema": formato}
    try:
        r = cliente.interactions.create(**pedido)
    except Exception as e:
        codigo = getattr(e, "status_code", None) or getattr(e, "code", None)
        registrar(archivo=etiqueta, modelo=MODELO, estado="error_api", codigo=codigo, detalle=str(e)[:300])
        if codigo == 400:
            raise ErrorExtraccion("api 400: parámetro no válido para esta familia de modelo; "
                                  f"revise thinking_level y el modelo fijado. Detalle: {e}")
        raise ErrorExtraccion(f"api {codigo}: {e}")
    u = r.usage
    texto = (r.output_text or "").strip()
    registrar(archivo=etiqueta, modelo=MODELO, estado=r.status, max_salida=max_salida, vacia=not texto,
              tokens_entrada=getattr(u, "total_input_tokens", None) or 0,
              tokens_salida=getattr(u, "total_output_tokens", None) or 0,
              tokens_razonamiento=getattr(u, "total_thought_tokens", None) or 0)
    return r.status, texto


def extraer(ruta, cliente, max_salida=MAX_SALIDA, nivel=NIVEL_RAZONAMIENTO) -> dict:
    nombre = Path(ruta).name
    texto = leer_pdf(ruta)
    sistema = (AQUI / "prompt_sistema.txt").read_text(encoding="utf-8")
    documento = texto.replace("<documento>", "").replace("</documento>", "")
    entrada = f"<documento>\n{documento}\n</documento>"

    # Respuesta truncada: se reintenta UNA vez con el doble de límite
    for limite in (max_salida, max_salida * 2):
        estado, salida = llamar(cliente, entrada, sistema, ESQUEMA_MODELO, limite, nivel, nombre)
        if estado != "incomplete":
            break
    else:
        raise ErrorExtraccion("modelo: respuesta truncada (incomplete) tras reintentar")
    if estado != "completed":
        raise ErrorExtraccion(f"modelo: estado inesperado '{estado}'")
    if not salida:  # se cobró y llegó vacía: no se reintenta a ciegas
        raise ErrorExtraccion("modelo: respuesta vacía (el consumo quedó en la bitácora)")
    try:
        datos = json.loads(salida)
        validate(datos, ESQUEMA)
    except (json.JSONDecodeError, ValidationError) as e:
        raise ErrorExtraccion(f"salida: no cumple el contrato ({str(e).splitlines()[0]})")

    alertas = verificar(datos, texto)
    registrar(archivo=nombre, estado="verificado", alertas=alertas)
    return {"veredicto": "REVISAR" if alertas else "CONSISTENTE", "datos": datos, "alertas": alertas}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python extractor.py ruta/factura.pdf")
    try:
        print(json.dumps(extraer(sys.argv[1], crear_cliente()), ensure_ascii=False, indent=2))
    except ErrorExtraccion as e:
        sys.exit(f"ERROR -> {e}")
