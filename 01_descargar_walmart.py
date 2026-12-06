#!/usr/bin/env python3
"""
01_descargar_walmart.py
-----------------------
Descarga y consolida el dataset oficial de Walmart Store Sales Forecasting:
- train.csv: Ventas semanales por tienda y departamento/producto.
- features.csv: Variables exógenas (promociones MarkDown1-5, temperatura, combustible, CPI, desempleo).
- stores.csv: Información física de tiendas (tipo y tamaño en pies cuadrados).
"""

import os
import sys
import urllib.request
import pandas as pd
import numpy as np

OUTPUT_DIR = r"C:\cTraderLogs\PROYECTO_WALMART_STOCK"

# Fuentes públicas confiables y directas del dataset de Walmart
BASE_URL = "https://raw.githubusercontent.com/SethiNik/Walmart-Store-sales-Forecasting/master/data/"
URLS = {
    "train.csv": BASE_URL + "train.csv",
    "features.csv": BASE_URL + "features.csv",
    "stores.csv": BASE_URL + "stores.csv"
}

def download_file(filename, url):
    target_path = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(target_path) and os.path.getsize(target_path) > 1000:
        print(f"  -> {filename} ya existe ({os.path.getsize(target_path):,} bytes). Omitiendo descarga.")
        return target_path
    
    print(f"  -> Descargando {filename} desde {url}...")
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    req = urllib.request.Request(url, headers=headers)
    
    with urllib.request.urlopen(req, timeout=30) as resp, open(target_path, 'wb') as f:
        f.write(resp.read())
        
    print(f"     Descarga completa: {os.path.getsize(target_path):,} bytes.")
    return target_path

def main():
    print("================================================================================")
    print("DESCARGA Y CONSOLIDACIÓN DEL DATASET DE WALMART (CONTROL DE STOCK Y VENTAS)")
    print("================================================================================")
    
    paths = {}
    for fname, url in URLS.items():
        try:
            paths[fname] = download_file(fname, url)
        except Exception as e:
            print(f"Error descargando {fname}: {e}")
            return

    print("\nCargando tablas y verificando relaciones...")
    df_train = pd.read_csv(paths["train.csv"])
    df_features = pd.read_csv(paths["features.csv"])
    df_stores = pd.read_csv(paths["stores.csv"])
    
    print(f"  - Ventas (train):       {df_train.shape[0]:,} filas x {df_train.shape[1]} columnas")
    print(f"  - Exógenas (features):  {df_features.shape[0]:,} filas x {df_features.shape[1]} columnas")
    print(f"  - Tiendas (stores):     {df_stores.shape[0]:,} filas x {df_stores.shape[1]} columnas")

    # Parsear fechas
    df_train['Date'] = pd.to_datetime(df_train['Date'])
    df_features['Date'] = pd.to_datetime(df_features['Date'])

    print("\nFusionando tablas maestras...")
    # Merge de ventas con features (por Store y Date)
    df_merged = pd.merge(df_train, df_features, on=['Store', 'Date'], how='left', suffixes=('', '_feat'))
    
    # Si IsHoliday se duplicó, limpiar
    if 'IsHoliday_feat' in df_merged.columns:
        df_merged.drop(columns=['IsHoliday_feat'], inplace=True)
        
    # Merge con stores (por Store)
    df_merged = pd.merge(df_merged, df_stores, on='Store', how='left')

    # Renombrar 'Dept' a 'Product_ID' para alinearlo al vocabulario de negocio de 1.pdf
    df_merged.rename(columns={'Dept': 'Product_ID'}, inplace=True)

    # Reemplazar valores NaN en promociones (MarkDowns) con 0.0 (significa sin promoción)
    for i in range(1, 6):
        col = f'MarkDown{i}'
        if col in df_merged.columns:
            df_merged[col] = df_merged[col].fillna(0.0)

    # Ordenar cronológicamente por producto y fecha
    df_merged = df_merged.sort_values(['Store', 'Product_ID', 'Date']).reset_index(drop=True)

    output_master = os.path.join(OUTPUT_DIR, "walmart_master_dataset.csv")
    df_merged.to_csv(output_master, index=False)
    
    print("================================================================================")
    print("DATASET MAESTRO GENERADO EXITOSAMENTE")
    print(f"Ruta:              {output_master}")
    print(f"Dimensiones:       {df_merged.shape[0]:,} registros x {df_merged.shape[1]} columnas")
    print(f"Productos únicos:  {df_merged['Product_ID'].nunique()} departamentos/productos")
    print(f"Tiendas únicas:    {df_merged['Store'].nunique()} sucursales")
    print(f"Rango de Fechas:   {df_merged['Date'].min().strftime('%Y-%m-%d')} a {df_merged['Date'].max().strftime('%Y-%m-%d')}")
    print("================================================================================")
    print("\nPrimeras 5 filas consolidadas:")
    print(df_merged[['Date', 'Store', 'Product_ID', 'Weekly_Sales', 'IsHoliday', 'MarkDown1', 'Fuel_Price']].head())

if __name__ == '__main__':
    main()
