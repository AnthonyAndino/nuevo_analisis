import sqlite3
from pathlib import Path
import pandas as pd

# --- 1) Cargar los datos ---
# Abrimos tienda.db en la MISMA carpeta de este script (ruta absoluta).
# Así funciona aunque ejecutes el script desde otra carpeta (evita "no such table: ventas").
db_path = Path(__file__).resolve().parent / "tienda.db"
con = sqlite3.connect(db_path)

# Traemos toda la tabla "ventas"; "fecha" se lee como fecha real (no como texto).
df = pd.read_sql("SELECT * FROM ventas", con, parse_dates=["fecha"])
con.close()

# Columna nueva: lo que se cobró en esa fila = cantidad x precio unitario.
df["total"] = df["cantidad"] * df["precio_unitario"]

# --- 2) Diagnóstico de duplicados ---
# Copias exactas: filas 100% idénticas a otra.
copias_exactas = df.duplicated().sum()
# Duplicados por factura: mismo número de factura repetido (aunque variara algún dato, cuenta igual).
dup_factura = df.duplicated(subset="factura").sum()
print("Copias exactas:", copias_exactas)
print("Duplicados por numero de factura:", dup_factura)
# Salida:
# Copias exactas: 80
# Duplicados por numero de factura: 80

# Filas duplicadas: las copias repetidas (sin contar la original), para ver en qué mes caen.
duplicadas = df[df.duplicated(subset="factura", keep="first")]
print(duplicadas["fecha"].dt.to_period("M").value_counts())
# Salida:
# fecha
# 2025-03    80
# Freq: M, Name: count, dtype: int64
# => las 80 duplicadas están TODAS en marzo 2025.

# --- 3) Limpieza ---
# Dejamos UNA sola fila por factura (la primera) y borramos las repetidas.
df = df.drop_duplicates(subset="factura", keep="first")

# --- 4) Filtro de meses + columna año ---
# Solo enero-octubre para comparar 2025 vs 2026 en igualdad de condiciones.
df = df[df["fecha"].dt.month <= 10].copy()
df["anio"] = df["fecha"].dt.year

# --- 5) Total por año y su variación ---
total = df.groupby("anio")["total"].sum()
cambio = (total[2026] - total[2025]) / total[2025] * 100
print("\nTotal corregido:")
print(total)
print(f"Cambio corregido: {cambio:.1f}%")
# Salida:
# Total corregido:
# anio
# 2025    90360900
# 2026    81968600
# Name: total, dtype: int64
# Cambio corregido: -9.3%

# --- 6) Total por ciudad y año ---
# Filas = ciudades, columnas = 2025 y 2026.
ciudad = df.pivot_table(index="ciudad", columns="anio", values="total", aggfunc="sum")
# Cambio en lempiras (2026 - 2025) y cambio en % respecto a 2025.
ciudad["cambio_L"] = ciudad[2026] - ciudad[2025]
ciudad["cambio_%"] = (ciudad["cambio_L"] / ciudad[2025] * 100).round(1)
print("\nPor ciudad:")
print(ciudad.sort_values("cambio_%"))
# Salida:
# anio                2025      2026  cambio_L  cambio_%
# ciudad
# San Pedro Sula  19023900  11758300  -7265600     -38.2
# Choluteca       18284500  17405400   -879100      -4.8
# Comayagua       18542900  17850700   -692200      -3.7
# La Ceiba        16834300  16685700   -148600      -0.9
# Tegucigalpa     17675300  18268500    593200       3.4

# --- 7) Bajar un nivel: productos en San Pedro Sula ---
sps = df[df["ciudad"] == "San Pedro Sula"]
prod = sps.pivot_table(index="producto", columns="anio", values="total", aggfunc="sum")
prod["cambio_L"] = prod[2026] - prod[2025]
print("\nSan Pedro Sula por producto:")
print(prod.sort_values("cambio_L"))
# Salida:
# anio           2025     2026  cambio_L
# producto
# Laptop     10962000  3834000  -7128000
# Monitor     2605500  2479500   -126000
# Teléfono    4734000  4689000    -45000
# Teclado      319200   305400    -13800
# Audífonos    403200   450400     47200

# --- 8) ¿Cuándo empezó? Ventas mensuales en San Pedro Sula ---
sps = sps.copy()
sps["mes"] = sps["fecha"].dt.month
mensual = sps.pivot_table(index="mes", columns="anio", values="total", aggfunc="sum")
print("\nSan Pedro Sula ventas mensuales:")
print(mensual)
# Salida:
# anio     2025     2026
# mes
# 1     1768900  1132400
# 2     1720000  1132700
# 3     2308800  1224900
# 4     2152900  1326200
# 5     1413100  1489600
# 6     1875100  1026300
# 7     1675200  1253500
# 8     2106800   846100
# 9     2128800  1417400
# 10    1874300   909200


df["mes"] = df["fecha"].dt.month
df.to_csv("ventas_limpias.csv", index=False)