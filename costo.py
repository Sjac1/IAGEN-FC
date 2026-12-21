"""Fase 5b: consumo medido en la bitácora y costo equivalente en el plan de pago."""
import json
from extractor import BITACORA

PRECIO_ENTRADA, PRECIO_SALIDA = 0.30, 2.50  # USD por millón; salida incluye razonamiento (consulta 21/12/2026)

filas = [json.loads(l) for l in BITACORA.read_text(encoding="utf-8").splitlines()]
filas = [f for f in filas if f.get("estado") == "completed" and f["archivo"].endswith(".pdf")]
if not filas:
    raise SystemExit("No hay llamadas completadas todavía.")
media = lambda k: sum(f[k] for f in filas) / len(filas)
e, s, r = media("tokens_entrada"), media("tokens_salida"), media("tokens_razonamiento")
costo = (e * PRECIO_ENTRADA + (s + r) * PRECIO_SALIDA) / 1e6
print(f"Llamadas medidas: {len(filas)}")
print(f"Tokens medios: entrada {e:.0f}, salida {s:.0f}, razonamiento {r:.0f}")
print(f"Costo por corrida = ({e:.0f}x{PRECIO_ENTRADA} + ({s:.0f}+{r:.0f})x{PRECIO_SALIDA}) / 1 000 000 = ${costo:.6f}")
print(f"1 000 corridas = ${costo * 1000:.2f}")
