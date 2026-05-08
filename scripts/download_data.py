import os
import ee
import geemap

def get_ee_project():
    return (
        os.getenv('EE_PROJECT') or
        os.getenv('GOOGLE_CLOUD_PROJECT') or
        os.getenv('CLOUDSDK_CORE_PROJECT') or
        'siapesq-desafio'
    )

def initialize_ee():
    project = get_ee_project()
    try:
        ee.Initialize(project=project)
        print(f'Earth Engine inicializado. project={project}')
    except Exception as e:
        print('Earth Engine não inicializado. Tentando autenticar...')
        ee.Authenticate()
        try:
            ee.Initialize(project=project)
            print(f'Earth Engine autenticado e inicializado. project={project}')
        except Exception as e2:
            raise e2

def bbox_to_gee_area(bbox):
    north, west, south, east = bbox
    return [west, south, east, north]

def export_image(image, region, filename, scale=1000, crs='EPSG:4326'):
    geemap.ee_export_image(
        image, filename=filename, scale=scale, region=region, crs=crs, file_per_band=False
    )

def download_ndvi(start_date, end_date, bbox, output_dir):
    area = bbox_to_gee_area(bbox)
    geom = ee.Geometry.Rectangle(area)
    print("-> Buscando dados Landsat 8 para garantir cobertura em 2025...")
    
    collection = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2') \
        .filterDate(start_date, end_date) \
        .filterBounds(geom) \
        .filter(ee.Filter.lt('CLOUD_COVER', 40))

    if collection.size().getInfo() == 0:
        print("❌ Erro: Nenhuma imagem Landsat 8 encontrada.")
        return

    def calculate_landsat_ndvi(img):
        ndvi = img.normalizedDifference(['SR_B5', 'SR_B4']).rename('NDVI')
        return img.addBands(ndvi)

    ndvi_collection = collection.map(calculate_landsat_ndvi).select('NDVI')
    ndvi_mean = ndvi_collection.mean().clip(geom)
    ndvi_min = ndvi_collection.min().clip(geom)
    
    export_image(ndvi_mean, area, os.path.join(output_dir, 'ndvi_media_abr_ago.tif'))
    export_image(ndvi_min, area, os.path.join(output_dir, 'ndvi_min_abr_ago.tif'))

def download_era5(start_date, end_date, bbox, output_dir):
    area = bbox_to_gee_area(bbox)
    geom = ee.Geometry.Rectangle(area)
    era5 = ee.ImageCollection('ECMWF/ERA5_LAND/DAILY_AGGR').filterDate(start_date, end_date).filterBounds(geom)
    t2m_mean = era5.select('temperature_2m').mean().clip(geom)
    precip_sum = era5.select('total_precipitation_sum').sum().clip(geom)
    frost_days = era5.select('temperature_2m_min').map(lambda img: img.lt(273.15).rename('frost')).sum().clip(geom)
    
    export_image(t2m_mean, area, os.path.join(output_dir, 't2m_media_abr_ago.tif'))
    export_image(precip_sum, area, os.path.join(output_dir, 'precipitacao_acumulada_abr_ago.tif'))
    export_image(frost_days, area, os.path.join(output_dir, 'dias_geada_abr_ago.tif'))

def download_altitude(bbox, output_dir):
    area = bbox_to_gee_area(bbox)
    geom = ee.Geometry.Rectangle(area)
    srtm = ee.Image('USGS/SRTMGL1_003').clip(geom)
    export_image(srtm, area, os.path.join(output_dir, 'altitude.tif'))

def download_land_use(bbox, output_dir):
    area = bbox_to_gee_area(bbox)
    geom = ee.Geometry.Rectangle(area)
    try:
        dataset = ee.ImageCollection('projects/mapbiomas-public/assets/brazil/lulc/v1')
        image = dataset.sort('version', False).first()
        last_band = image.bandNames().getInfo()[-1]
        land_use = image.select(last_band).clip(geom)
        print(f"-> Usando MapBiomas ({last_band}) para cenário 2025")
        export_image(land_use, area, os.path.join(output_dir, 'uso_do_solo.tif'), scale=1000)
    except Exception as e:
        print(f"Erro MapBiomas: {e}")

def main(start_date, end_date, bbox, raw_dir):
    os.makedirs(raw_dir, exist_ok=True)
    initialize_ee()
    print('Download NDVI...')
    download_ndvi(start_date, end_date, bbox, raw_dir)
    print('Download clima ERA5...')
    download_era5(start_date, end_date, bbox, raw_dir)
    print('Download altitude...')
    download_altitude(bbox, raw_dir)
    print('Download uso do solo...')
    download_land_use(bbox, raw_dir)
    print('Download concluído.')

if __name__ == '__main__':
    pass