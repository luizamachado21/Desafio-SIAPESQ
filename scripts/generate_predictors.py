import os
import xarray as xr
import rioxarray as rxr

def generate_temperature_celsius(temperature_raster, output_path):
    if not os.path.exists(temperature_raster): return False
    da = rxr.open_rasterio(temperature_raster).squeeze()
    
    # Salva apenas o que é maior que -50 (joga o NoData -9999 fora)
    da_valid = da.where(da > -50)
    
    # Se o valor máximo for maior que 150, é Kelvin. Se não, já é Celsius!
    if float(da_valid.max()) > 150:
        da_celsius = da_valid - 273.15
    else:
        da_celsius = da_valid
    
    da_celsius = da_celsius.fillna(-9999)
    da_celsius.rio.write_crs(da.rio.crs, inplace=True)
    da_celsius.rio.write_nodata(-9999, encoded=True, inplace=True)
    da_celsius.rio.to_raster(output_path, compress='lzw', dtype="float32", nodata=-9999)
    return True

def generate_heat_days(temperature_raster, output_path, threshold=30):
    if not os.path.exists(temperature_raster): return False
    da = rxr.open_rasterio(temperature_raster).squeeze()
    
    da_valid = da.where(da > -50)
    
    if float(da_valid.max()) > 150:
        temp_c = da_valid - 273.15
    else:
        temp_c = da_valid
    
    # Cria a máscara: Maior que 30 vira 1, senão 0.
    heat = xr.where(temp_c > threshold, 1, 0)
    heat = heat.where(temp_c.notnull(), -9999)
    
    heat.rio.write_crs(da.rio.crs, inplace=True)
    heat.rio.write_nodata(-9999, encoded=True, inplace=True)
    heat.rio.to_raster(output_path, compress='lzw', dtype="int16", nodata=-9999)
    return True

def main():
    processed_dir = 'data/processed'
    temp_file = os.path.join(processed_dir, 't2m_media_abr_ago.tif')
    if os.path.exists(temp_file):
        generate_temperature_celsius(temp_file, os.path.join(processed_dir, 'temperatura_media_celsius.tif'))
        generate_heat_days(temp_file, os.path.join(processed_dir, 'dias_calor.tif'), 20)

if __name__ == "__main__":
    main()