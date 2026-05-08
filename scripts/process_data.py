import os
import numpy as np
import xarray as xr
import rioxarray as rxr
from rasterio.enums import Resampling

class GeospatialProcessor:
    def __init__(self, target_crs="EPSG:4326", target_res=0.01, nodata_val=-9999):
        self.target_crs = target_crs
        self.target_res = target_res
        self.nodata_val = nodata_val
        self.master_grid = None

    def load_and_format_raster(self, filepath):
        """Carrega raster e garante CRS definido."""
        da = rxr.open_rasterio(filepath, masked=True).squeeze()
        if da.rio.crs is None:
            da.rio.write_crs(self.target_crs, inplace=True)
        return da

    def create_master_grid(self, bbox):
        """Cria grade de referência a partir da bbox [N, W, S, E]."""
        north, west, south, east = bbox
        minx, miny, maxx, maxy = west, south, east, north
        lon = xr.DataArray(np.arange(minx, maxx, self.target_res), dims=("x",))
        lat = xr.DataArray(np.arange(maxy, miny, -self.target_res), dims=("y",))
        self.master_grid = xr.Dataset(coords={"y": lat, "x": lon})
        self.master_grid.rio.write_crs(self.target_crs, inplace=True)
        return self.master_grid

    def aggregate_ndvi(self, raw_ndvi_path, output_mean_path, output_min_path):
        """Agrega NDVI em média e mínimo."""
        ds = xr.open_dataset(raw_ndvi_path)
        ndvi_mean = ds['NDVI'].mean(dim='time')
        ndvi_min = ds['NDVI'].min(dim='time')
        ndvi_mean.rio.write_crs(self.target_crs, inplace=True)
        ndvi_min.rio.write_crs(self.target_crs, inplace=True)
        ndvi_mean.rio.write_nodata(self.nodata_val, encoded=True, inplace=True)
        ndvi_min.rio.write_nodata(self.nodata_val, encoded=True, inplace=True)
        ndvi_mean.rio.to_raster(output_mean_path, compress='lzw', nodata=self.nodata_val)
        ndvi_min.rio.to_raster(output_min_path, compress='lzw', nodata=self.nodata_val)

    def aggregate_era5(self, raw_era5_path, output_t2m_path, output_precip_path, output_frost_path):
        """Agrega ERA5: média de temperatura, soma de precipitação e conta de geada."""
        ds = xr.open_dataset(raw_era5_path)
        t2m_mean = ds['t2m'].mean(dim='time')
        precip_sum = ds['tp'].sum(dim='time')
        frost_days = (ds['t2m'] < 273.15).sum(dim='time')
        t2m_mean.rio.write_crs(self.target_crs, inplace=True)
        precip_sum.rio.write_crs(self.target_crs, inplace=True)
        frost_days.rio.write_crs(self.target_crs, inplace=True)
        t2m_mean.rio.write_nodata(self.nodata_val, encoded=True, inplace=True)
        precip_sum.rio.write_nodata(self.nodata_val, encoded=True, inplace=True)
        frost_days.rio.write_nodata(self.nodata_val, encoded=True, inplace=True)
        t2m_mean.rio.to_raster(output_t2m_path, compress='lzw', nodata=self.nodata_val)
        precip_sum.rio.to_raster(output_precip_path, compress='lzw', nodata=self.nodata_val)
        frost_days.rio.to_raster(output_frost_path, compress='lzw', nodata=self.nodata_val)

    def process_variable(self, filepath, var_type, output_path):
        """Processa raster: reprojeta, reamostra e alinha."""
        print(f"Processando {os.path.basename(filepath)} ({var_type})")
        da = self.load_and_format_raster(filepath)
        
        # Converter Kelvin para Celsius se for temperatura
        if 't2m' in filepath or 'temperatura' in filepath.lower():
            da = da - 273.15
            print(f"  Convertendo Kelvin para Celsius")
        
        if var_type == 'continuous':
            resampling_method = Resampling.bilinear
        elif var_type == 'categorical':
            resampling_method = Resampling.nearest
        else:
            raise ValueError("Tipo deve ser 'continuous' ou 'categorical'")
        
        da_aligned = da.rio.reproject_match(
            self.master_grid,
            resampling=resampling_method,
            nodata=self.nodata_val
        )
        da_aligned = da_aligned.fillna(self.nodata_val)
        da_aligned.rio.write_nodata(self.nodata_val, encoded=True, inplace=True)
        da_aligned.rio.to_raster(output_path, compress='lzw')
        print(f"Salvo: {output_path}")
        return da_aligned