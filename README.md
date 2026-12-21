# IAGEN-FC
# Extractor verificado de facturas (Ecuador)

PDF con texto -> JSON validado + alertas. Modelo: `gemini-3.5-flash-lite` (Interactions API, plan gratuito).

## Requisitos
Python 3.10 o superior e internet.

## Instalación
    python -m venv .venv
    .venv\Scripts\activate          # Windows
    source .venv/bin/activate       # Linux o Mac
    pip install -r requirements.txt

## Clave (gratuita)
1. Entre a https://aistudio.google.com/apikey y cree una clave.
2. Copie `.env.example` como `.env` y escriba la clave después de `GEMINI_API_KEY=`.
Nunca suba `.env` al repositorio.

## Ejecución
    python generar_casos.py                   # crea las facturas ficticias
    python extractor.py casos/01_normal.pdf   # una factura
    python prueba_frontera.py                 # Fase 1b -> resultados/frontera.md
    python correr_pruebas.py                  # Fase 4  -> resultados/tabla_pruebas.md
    python costo.py                           # Fase 5b

El plan gratuito limita las llamadas por minuto; si aparece el error 429, espere un minuto.

## Salida esperada (01_normal.pdf)
    {"veredicto": "CONSISTENTE", "datos": {"ruc_emisor": "1399999999001", ... "total": "115.00"}, "alertas": []}

## Privacidad y permisos
El plan gratuito puede usar los datos enviados para mejorar productos de Google: use solo facturas ficticias.
El modelo no tiene herramientas ni acceso a archivos; solo recibe texto. Traza: `resultados/bitacora.jsonl`.

## Límites
No lee PDF escaneados (no hay OCR). No valida contra el SRI. No declara impuestos ni da asesoría.
