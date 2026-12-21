# Extractor verificado de facturas (Ecuador)

Convierte una factura en PDF (con texto) en un JSON validado y avisa cuando algo no cuadra.
La IA **solo extrae**; las comprobaciones las hace código determinista.

- **Modelo fijado:** `gemini-3.5-flash-lite` (Interactions API)
- **Lenguaje:** Python 3.10 o superior

## Cómo funciona

```mermaid
flowchart LR
    A[PDF] --> B[Validar entrada] --> C[Modelo] --> D[Validar JSON] --> E[Verificar] --> F[Resultado y bitácora]
```

| Código determinista | Modelo |
|---|---|
| Valida tipo, tamaño (máx. 2 MB), páginas (máx. 3) y texto (máx. 8 000 caracteres) | Lee el texto y devuelve los campos |
| Valida el JSON contra el esquema | Responde `no consta` si falta un campo |
| Comprueba que los valores estén en el documento, la suma, la fecha, el RUC y la clave de acceso (módulo 11) | No calcula ni corrige |

## Instalación

```bash
git clone https://github.com/Sjac1/IAGEN-FC.git
cd IAGEN-FC
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python generar_casos.py
.venv/Scripts/python extractor.py casos/01_normal.pdf
```

Activa el entorno virtual:

```bash
.venv\Scripts\activate       # Windows
source .venv/bin/activate    # Linux o macOS
```

Instala las dependencias:

```bash
pip install -r requirements.txt
```

## Configurar la clave

1. Crea una clave en <https://aistudio.google.com/apikey>.
2. Copia `.env.example` como `.env`.
3. Pega la clave: `GEMINI_API_KEY=tu_clave`

El archivo `.env` está en `.gitignore`. **Nunca lo subas al repositorio.**

## Uso

```bash
python extractor.py casos/01_normal.pdf
```

Salida esperada:

```json
{
  "veredicto": "CONSISTENTE",
  "datos": {
    "ruc_emisor": "1399999999001",
    "razon_social_emisor": "Comercial Ficticia de Prueba",
    "numero_factura": "001-001-000000123",
    "fecha_emision": "15/12/2026",
    "identificacion_comprador": "1300000000",
    "clave_acceso": "1512202601139999999900110010010000001231234567811",
    "subtotal_sin_impuestos": "100.00",
    "iva": "15.00",
    "otros_valores": "no consta",
    "total": "115.00"
  },
  "alertas": []
}
```

Si hay alertas, el veredicto es `REVISAR`.

## Pruebas

| Comando | Qué hace | Salida |
|---|---|---|
| `python generar_casos.py` | Vuelve a crear las facturas ficticias | `casos/` |
| `python prueba_frontera.py` | Compara extracción y cálculo de módulo 11 con la IA | `resultados/frontera.md` |
| `python correr_pruebas.py` | Ejecuta los casos normales, límite y hostiles | `resultados/tabla_pruebas.md` |
| `python costo.py` | Calcula el costo a partir de la bitácora (ejecutar después de las pruebas) | Consola |

## Errores manejados

- **Error 400:** parámetro no válido para el modelo; se explica en el mensaje.
- **Respuesta truncada:** se reintenta una vez con el doble de límite.
- **Respuesta vacía:** no se reintenta y el consumo queda registrado.
- **Error 429:** límite de llamadas del plan gratuito; espera un minuto y vuelve a intentar.

## Estructura

```
extractor.py         Flujo principal
esquema.py           Contrato de salida
verificacion.py      Reglas de verificación
prompt_sistema.txt   Prompt de sistema
casos/               Facturas de prueba
resultados/          Tablas y bitácora (bitacora.jsonl)
```

## Privacidad y permisos

El plan gratuito puede usar los datos enviados para mejorar productos de Google: **usa solo facturas ficticias**.
El modelo no tiene herramientas ni acceso a archivos; solo recibe texto.

## Límites

No lee PDF escaneados (no hay OCR), no valida contra el SRI, no declara impuestos ni da asesoría.
