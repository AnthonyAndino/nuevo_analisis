import sqlite3          # Driver nativo de Python para bases de datos SQLite (no requiere servidor ni instalar nada)
from pathlib import Path  # Para construir la ruta del .db respecto a la carpeta del script
import numpy as np      # Lo usamos SOLO para el generador de números aleatorios (precios, ciudades, fechas, cantidades)
import pandas as pd     # Para armar la tabla, filtrar, duplicar y escribir a la base de datos

# Generador aleatorio con semilla fija (7).
# ¿Por qué? Para que la base de datos salga SIEMPRE igual en cada ejecución (reproducibilidad).
# Si no fijaras la semilla, cada corrida generaría ventas distintas.
rng = np.random.default_rng(7)

# n = 12000 es el número de filas "base" (ventas) que vamos a simular.
# Después de quitar algunas (2026 SP Sula) y duplicar otras (marzo 2025) el total final cambia.
n = 12000

# Ciudades donde opera la tienda (Honduras). Se elegirán al azar fila por fila.
ciudades = ["Tegucigalpa", "San Pedro Sula", "La Ceiba", "Choluteca", "Comayagua"]

# Catálogo de precios: la clave es el producto y el valor su precio unitario.
# Usamos un dict porque luego con un .map() convertimos "producto" -> "precio_unitario" automáticamente.
precios = {"Laptop": 18000, "Teléfono": 9000, "Audífonos": 800,
           "Monitor": 4500, "Teclado": 600}

# Rango completo de fechas que cubre el negocio: del 1-ene-2025 al 31-oct-2026 (día por día).
dias = pd.date_range("2025-01-01", "2026-10-31")

# Construimos el DataFrame (tabla) con 4 columnas iniciales, cada una con n valores aleatorios:
#   - fecha:    escoge n fechas al azar de "dias"
#   - ciudad:   escoge n ciudades al azar de "ciudades"
#   - producto: escoge n productos al azar (las claves del dict "precios")
#   - cantidad: enteros entre 1 y 4  (rng.integers(1, 5) excluye el 5, o sea: 1,2,3,4)
df = pd.DataFrame({
    "fecha": rng.choice(dias, n),
    "ciudad": rng.choice(ciudades, n),
    "producto": rng.choice(list(precios), n),
    "cantidad": rng.integers(1, 5, n),
})

# Creamos la columna precio_unitario a partir del producto, usando el catálogo "precios".
# El porqué: el precio depende del producto, no es un número suelto; así queda coherente.
df["precio_unitario"] = df["producto"].map(precios)

# ---------------------------------------------------------------------------
# PROBLEMA #1 (intencional): la caída de laptops en San Pedro Sula en 2026.
# "cae" es una MÁSCARA booleana = True en las filas que cumplen las 3 condiciones:
#   año 2026  Y  ciudad San Pedro Sula  Y  producto Laptop.
# (df["fecha"].dt.year funciona porque "fecha" todavía es un tipo fecha, no texto).
cae = (df["fecha"].dt.year == 2026) & (df["ciudad"] == "San Pedro Sula") & (df["producto"] == "Laptop")

# Aquí NO borramos todo: de esas filas caemos/eliminamos ~60% al azar.
#   - rng.random(len(df)) < 0.6  -> True en ~60% de TODAS las filas
#   - cae & (...)                -> solo borra las que además cumplen "cae"
#   - df[~( ... )]               -> el ~ niega: conservamos todo MENOS esas.
# Resultado: simulamos que en 2026 SP Sula vende muchas menos laptops (anomalía a descubrir).
# reset_index(drop=True) renumera las filas 0..N para que no queden índices con huecos.
df = df[~(cae & (rng.random(len(df)) < 0.6))].reset_index(drop=True)

# Creamos el número de factura consecutivo 1..N en la PRIMERA columna.
# Se hace DESPUÉS de filtrar para que la numeración no tenga huecos.
df.insert(0, "factura", range(1, len(df) + 1))

# ---------------------------------------------------------------------------
# PROBLEMA #2 (intencional): facturas duplicadas en marzo 2025 (cambio de sistema).
# Tomamos todas las filas de marzo 2025:
#   fecha >= 2025-03-01  Y  fecha < 2025-04-01
# y de ellas sacamos una muestra de 80 filas.
# random_state=1 fija la muestra para que sea reproducible.
marzo = df[(df["fecha"] >= "2025-03-01") & (df["fecha"] < "2025-04-01")].sample(80, random_state=1)

# Pegamos (concat) esas 80 filas de nuevo al DataFrame.
# Como conservan el MISMO número de factura y los mismos datos, quedan DUPLICADAS:
# simula que un sistema nuevo reimportó esas facturas. Esto ensucia la base a propósito.
df = pd.concat([df, marzo], ignore_index=True)

# Pasamos la fecha a texto "AAAA-MM-DD".
# ¿Por qué? SQLite no tiene un tipo fecha nativo; guardar texto ISO es lo estándar y sigue siendo
# ordenable/comparable (por eso "2025-03-01" < "2025-04-01" funciona como texto).
df["fecha"] = df["fecha"].dt.strftime("%Y-%m-%d")

# Abrimos/creamos tienda.db SIEMPRE en la carpeta de este script (ruta absoluta).
# ¿Por qué? Con ruta relativa ("tienda.db") SQLite usa la carpeta desde donde ejecutas;
# si corres desde otra carpeta, crea una base vacía distinta. Así evitamos ese error.
db_path = Path(__file__).resolve().parent / "tienda.db"
con = sqlite3.connect(db_path)

# Escribimos el DataFrame como tabla "ventas".
#   if_exists="replace" -> si la tabla ya existe, la borra y la vuelve a crear (idempotente).
#   index=False         -> no guardamos el índice de pandas como columna extra.
df.to_sql("ventas", con, if_exists="replace", index=False)

# Cerramos la conexión para que los cambios queden guardados en disco.
con.close()
