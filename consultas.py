import sqlite3
from pathlib import Path
import pandas as pd

# Base de datos en la misma carpeta que el script
db_path = Path(__file__).resolve().parent / "tienda.db"
con = sqlite3.connect(db_path)

# Mostrar todas las filas y un ancho de consola fijo
pd.set_option("display.max_rows", None)
pd.set_option("display.width", 120)

# Primeras 5 ventas
q1 = """
SELECT * FROM ventas LIMIT 5;
"""
# Resultado: 5 filas (factura 1-5), fechas de 2026, columnas factura/fecha/ciudad/producto/cantidad/precio_unitario.

# Total por año (solo enero-octubre)
q2 = """
SELECT strftime('%Y', fecha) AS anio,
       SUM(cantidad * precio_unitario) AS total_lempiras
FROM ventas
WHERE strftime('%m', fecha) <= '10'
GROUP BY anio;
"""
# Resultado: 2025 = 91,558,900 lempiras; 2026 = 81,968,600 lempiras.

# Total por ciudad y año (solo enero-octubre)
q3 = """
SELECT ciudad,
       strftime('%Y', fecha) AS anio,
       SUM(cantidad * precio_unitario) AS total_lempiras
FROM ventas
WHERE strftime('%m',fecha) <= '10'
GROUP BY ciudad, anio
ORDER BY ciudad, anio;
"""
# Resultado (2025 / 2026):
#   Choluteca       18,492,800 / 17,405,400
#   Comayagua       18,842,000 / 17,850,700
#   La Ceiba        16,969,200 / 16,685,700
#   San Pedro Sula  19,251,000 / 11,758,300  <- caída fuerte en 2026
#   Tegucigalpa     18,003,900 / 18,268,500

# Facturas que aparecen más de una vez
q4 = """
SELECT factura, COUNT(*) AS veces
FROM ventas
GROUP BY factura
HAVING COUNT(*) > 1;
"""
# Resultado: 80 facturas duplicadas, todas con "veces = 2" (todas de marzo 2025).

# Título -> consulta
consultas = {
    "1. Primeras 5 filas": q1,
    "2. Total por año (hasta octubre)": q2,
    "3. Total por ciudad y año (hasta octubre)": q3,
    "4. Facturas duplicadas": q4,
}

# Ejecutar e imprimir cada consulta
for titulo, sql in consultas.items():
    print("\n" + "=" * 50)
    print(titulo)
    print("=" * 50)
    print(pd.read_sql(sql, con))

con.close()
