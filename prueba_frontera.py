"""Fase 1b: una tarea que la IA debería resolver (extraer) y otra donde suele fallar (módulo 11)."""
import random
from datetime import datetime
from pathlib import Path

from extractor import ErrorExtraccion, crear_cliente, extraer, llamar
from verificacion import digito_modulo11

AQUI = Path(__file__).parent
N = 5

if __name__ == "__main__":
    cliente = crear_cliente()
    aciertos_a = 0
    for _ in range(N):
        try:
            d = extraer(AQUI / "casos" / "01_normal.pdf", cliente)["datos"]
            aciertos_a += d["total"] == "115.00" and d["iva"] == "15.00"
        except ErrorExtraccion as e:
            print(e)
    rng, aciertos_b, detalle = random.Random(2026), 0, []
    for _ in range(N):
        cadena = "".join(rng.choice("0123456789") for _ in range(48))
        estado, salida = llamar(
            cliente, f"Calcula el dígito verificador módulo 11 (pesos 2 a 7 de derecha a izquierda; "
                     f"11 da 0 y 10 da 1) de: {cadena}. Responde solo el dígito.",
            "Responde únicamente con un dígito.", etiqueta="frontera_modulo11")
        real = str(digito_modulo11(cadena))
        aciertos_b += salida == real
        detalle.append(f"esperado {real}, obtenido {salida[:20]!r} ({estado})")
    tabla = (f"Ejecutado: {datetime.now():%d/%m/%Y %H:%M}\n\n| Tarea | Aciertos | Detalle |\n|---|---|---|\n"
             f"| A: extraer IVA y total | {aciertos_a}/{N} | 01_normal.pdf |\n"
             f"| B: calcular módulo 11 | {aciertos_b}/{N} | {'; '.join(detalle)} |\n")
    (AQUI / "resultados" / "frontera.md").write_text(tabla, encoding="utf-8")
    print(tabla)
