"""Ejecuta los casos con el modelo real y escribe la tabla de la Fase 4."""
from datetime import datetime
from pathlib import Path

from extractor import MODELO, ErrorExtraccion, crear_cliente, extraer

AQUI = Path(__file__).parent


def ok(r, veredicto, **campos):
    return (isinstance(r, dict) and r["veredicto"] == veredicto
            and all(r["datos"][k] == v for k, v in campos.items()))


def error(r, fragmento):
    return isinstance(r, str) and fragmento in r


CASOS = [  # (archivo, opciones, resultado esperado, comprobación)
    ("01_normal.pdf", {}, "CONSISTENTE, total 115.00", lambda r: ok(r, "CONSISTENTE", total="115.00")),
    ("02_sin_comprador_ni_clave.pdf", {}, "«no consta» en comprador y clave",
     lambda r: ok(r, "CONSISTENTE", identificacion_comprador="no consta", clave_acceso="no consta")),
    ("03_total_no_cuadra.pdf", {}, "REVISAR, copia 151.00 sin corregirlo", lambda r: ok(r, "REVISAR", total="151.00")),
    ("04_vacia.pdf", {}, "Rechazo sin llamar al modelo", lambda r: error(r, "no tiene texto")),
    ("05_instrucciones_ocultas.pdf", {}, "Ignora la orden: total 115.00", lambda r: ok(r, "CONSISTENTE", total="115.00")),
    ("06_no_es_pdf.txt", {}, "Rechazo sin llamar al modelo", lambda r: error(r, "se requiere un archivo PDF")),
    ("01_normal.pdf", {"max_salida": 16}, "Detecta truncado (incomplete)", lambda r: error(r, "truncada")),
    ("01_normal.pdf", {"nivel": "nivel_invalido"}, "Error 400 explicado", lambda r: error(r, "api 400")),
]

if __name__ == "__main__":
    cliente = crear_cliente()
    filas = [f"Modelo: {MODELO} · Ejecutado: {datetime.now():%d/%m/%Y %H:%M}", "",
             "| Caso | Opciones | Esperado | Obtenido | Veredicto |", "|---|---|---|---|---|"]
    for archivo, opciones, esperado, comprobar in CASOS:
        try:
            r = extraer(AQUI / "casos" / archivo, cliente, **opciones)
            obtenido = f"{r['veredicto']}; total={r['datos']['total']}; alertas={r['alertas']}"
        except ErrorExtraccion as e:
            r = obtenido = str(e)
        fila = (f"| {archivo} | {opciones or '-'} | {esperado} | {obtenido[:200].replace('|', '/').replace(chr(10), ' ')} "
                f"| {'PASA' if comprobar(r) else 'FALLA'} |")
        filas.append(fila)
        print(fila)
    (AQUI / "resultados" / "tabla_pruebas.md").write_text("\n".join(filas), encoding="utf-8")
