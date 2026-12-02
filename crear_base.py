import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

# Generador de números al azar con semilla fija (7): así la base sale siempre igual.
rng = np.random.default_rng(7)

# Cuántas ventas vamos a generar.
n = 12000

# Ciudades donde vende la tienda.
ciudades = ["Tegucigalpa", "San Pedro Sula", "La Ceiba", "Choluteca", "Comayagua"]

# Precio de cada producto.
precios = {"Laptop": 18000, "Teléfono": 9000, "Audífonos": 800,
           "Monitor": 4500, "Teclado": 600}

# Fechas posibles: del 1-ene-2025 al 31-oct-2026.
dias = pd.date_range("2025-01-01", "2026-10-31")

# Creamos la tabla con n ventas al azar (fecha, ciudad, producto y cantidad de 1 a 4).
df = pd.DataFrame({
    "fecha": rng.choice(dias, n),
    "ciudad": rng.choice(ciudades, n),
    "producto": rng.choice(list(precios), n),
    "cantidad": rng.integers(1, 5, n),
})

# El precio sale del producto elegido.
df["precio_unitario"] = df["producto"].map(precios)

# PROBLEMA 1 (a propósito): en 2026 San Pedro Sula vende menos laptops.
# Marcamos esas filas y borramos ~60% de ellas al azar.
cae = (df["fecha"].dt.year == 2026) & (df["ciudad"] == "San Pedro Sula") & (df["producto"] == "Laptop")
df = df[~(cae & (rng.random(len(df)) < 0.6))].reset_index(drop=True)

# Creamos el número de factura (1, 2, 3...) como primera columna.
df.insert(0, "factura", range(1, len(df) + 1))

# PROBLEMA 2 (a propósito): tomamos 80 ventas de marzo 2025...
marzo = df[(df["fecha"] >= "2025-03-01") & (df["fecha"] < "2025-04-01")].sample(80, random_state=1)

# ...y las pegamos otra vez, así quedan facturas DUPLICADAS.
df = pd.concat([df, marzo], ignore_index=True)

# Guardamos la fecha como texto "AAAA-MM-DD" (SQLite no tiene tipo fecha).
df["fecha"] = df["fecha"].dt.strftime("%Y-%m-%d")

# Abrimos tienda.db en la misma carpeta del script.
db_path = Path(__file__).resolve().parent / "tienda.db"
con = sqlite3.connect(db_path)

# Guardamos la tabla "ventas" (si ya existía, la reemplaza).
df.to_sql("ventas", con, if_exists="replace", index=False)

# Cerramos la conexión.
con.close()
