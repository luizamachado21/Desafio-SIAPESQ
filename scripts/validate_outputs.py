import os
import yaml
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import rioxarray as rxr
import pandas as pd

def validate_raster(filepath, expected_crs, expected_res):
    da = rxr.open_rasterio(filepath).squeeze()
    print(f"Gerando mapa de validação para {os.path.basename(filepath)}")

    os.makedirs('outputs/maps', exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 6))
    
    # A REGRA INFALÍVEL PARA LIMPAR A "FOTO":
    # Remove qualquer absurdo (como o -9999 e o -32768) da visualização
    da_plot = da.where(da > -1000)
    
    # Cores inteligentes
    if "celsius" in filepath or "t2m" in filepath:
        da_plot.plot(ax=ax, cmap='coolwarm', robust=True)
    elif "calor" in filepath:
        da_plot.plot(ax=ax, cmap='Reds', robust=True)
    elif "geada" in filepath:
        da_plot.plot(ax=ax, cmap='Blues', robust=True)
    elif "uso_do_solo" in filepath:
        da_plot = da_plot.where(da_plot > 0)
        da_plot.plot(ax=ax, cmap='tab20')
    else:
        da_plot.plot(ax=ax, cmap='viridis', robust=True)

    plt.title(os.path.basename(filepath))
    plt.savefig(f"outputs/maps/{os.path.basename(filepath).replace('.tif', '.png')}")
    plt.close()

def create_metadata(processed_dir, output_file):
    metadata = []
    for file in os.listdir(processed_dir):
        if file.endswith('.tif'):
            da = rxr.open_rasterio(os.path.join(processed_dir, file))
            metadata.append({
                'file': file, 'crs': str(da.rio.crs), 
                'resolution': da.rio.resolution(), 'nodata': da.rio.nodata
            })
    pd.DataFrame(metadata).to_csv(output_file, index=False)

def main():
    with open("config.yaml", "r") as f:
        config = yaml.safe_load(f)

    processed_dir = 'data/processed'
    for file in os.listdir(processed_dir):
        if file.endswith('.tif'):
            validate_raster(os.path.join(processed_dir, file), config['target_crs'], config['target_resolution'])

    create_metadata(processed_dir, 'outputs/metadata.csv')
    print("Mapas gerados com sucesso!")

if __name__ == "__main__":
    main()