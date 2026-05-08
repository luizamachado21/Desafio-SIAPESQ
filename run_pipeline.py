import argparse
import os
import sys
import yaml
import shutil
from scripts.download_data import main as download_main
from scripts.process_data import GeospatialProcessor
from scripts.generate_predictors import main as generate_main
from scripts.validate_outputs import main as validate_main

def parse_bbox(area_str):
    """Lê área no formato Norte,Oeste,Sul,Leste."""
    n, w, s, e = map(float, area_str.split(','))
    return (n, w, s, e)

def main():
    parser = argparse.ArgumentParser(description="Pipeline de variáveis ambientais para SDM")
    parser.add_argument("--occurrences", required=True, help="CSV de ocorrências")
    parser.add_argument("--start-date", required=True, help="Data inicial YYYY-MM-DD")
    parser.add_argument("--end-date", required=True, help="Data final YYYY-MM-DD")
    parser.add_argument("--area", required=True, help="Norte,Oeste,Sul,Leste")
    parser.add_argument("--output", required=True, help="Pasta de saída")
    args = parser.parse_args()

    with open("config.yaml", "r") as f:
        config = yaml.safe_load(f)

    os.makedirs(args.output, exist_ok=True)
    raw_dir = 'data/raw'
    interim_dir = 'data/interim'
    processed_dir = 'data/processed'
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(interim_dir, exist_ok=True)
    os.makedirs(processed_dir, exist_ok=True)

    bbox = parse_bbox(args.area)

    print("Passo 1: baixando dados")
    download_main(args.start_date, args.end_date, bbox, raw_dir)

    print("Passo 2: organizando arquivos brutos")
    processor = GeospatialProcessor(
        target_crs=config['target_crs'],
        target_res=config['target_resolution']
    )

    raw_to_interim = {
        'ndvi_media_abr_ago': os.path.join(raw_dir, 'ndvi_media_abr_ago.tif'),
        'ndvi_min_abr_ago': os.path.join(raw_dir, 'ndvi_min_abr_ago.tif'),
        't2m_media_abr_ago': os.path.join(raw_dir, 't2m_media_abr_ago.tif'),
        'precipitacao_acumulada_abr_ago': os.path.join(raw_dir, 'precipitacao_acumulada_abr_ago.tif'),
        'dias_geada_abr_ago': os.path.join(raw_dir, 'dias_geada_abr_ago.tif'),
        'altitude': os.path.join(raw_dir, 'altitude.tif'),
        'uso_do_solo': os.path.join(raw_dir, 'uso_do_solo.tif')
    }

    for name, path in raw_to_interim.items():
        if os.path.exists(path):
            shutil.copy(path, os.path.join(interim_dir, f"{name}.tif"))
        else:
            print(f"Arquivo bruto ausente: {path}")

    print("Passo 3: processando dados")
    processor.create_master_grid(bbox)

    variables = config['variables']
    for var in variables['continuous'] + variables['categorical']:
        interim_file = os.path.join(interim_dir, f"{var}.tif")
        if os.path.exists(interim_file):
            processed_file = os.path.join(processed_dir, f"{var}.tif")
            tipo = 'continuous' if var in variables['continuous'] else 'categorical'
            processor.process_variable(interim_file, tipo, processed_file)
        else:
            print(f"Arquivo intermediário ausente: {interim_file}")

    print("Passo 4: gerando preditores")
    generate_main()

    print("Passo 5: validando saídas")
    validate_main()

    for file in os.listdir(processed_dir):
        if file.endswith('.tif'):
            shutil.copy(os.path.join(processed_dir, file), args.output)

    print("Pipeline concluído com sucesso!")

if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
    sys.exit(0)