# Pipeline Desafiio SIAPESQ - Dados ambientais para SDM 

Pipeline para processar dados ambientais de alta resolução temporal usando Google Earth Engine (GEE), com foco em modelagem de distribuição de espécies (SDM) para canola.

## Instalação

### 1. Instale as dependências:
```bash
# No Windows, use 'py' ao invés de 'python'
py -m pip install -r requirements.txt
```

### 2. Configure o Earth Engine:

**Opção A: Usar o script Python (recomendado)**
```bash
py authenticate_gee.py
```

> O projeto padrão usado é `siapesq-desafio`.
> Se quiser usar outro projeto, defina `EE_PROJECT` antes.


Um navegador será aberto para você fazer login na sua conta Google. 

## Uso

### Opção 1: Comando direto
```bash
# No Windows, use 'py' ao invés de 'python'
py run_pipeline.py --occurrences ocorrencias_canola_sdm_desafio.csv --start-date 2025-04-01 --end-date 2025-09-30 --area="-20,-58,-35,-43"  --output outputs/rasters
```


Este arquivo instala dependências automaticamente e executa o pipeline.

**Parâmetros:**
- `--occurrences`: CSV com coordenadas de ocorrências de canola
- `--start-date`: Data inicial no formato YYYY-MM-DD
- `--end-date`: Data final no formato YYYY-MM-DD
- `--area`: Bbox da área de estudo como `Norte,Oeste,Sul,Leste`
- `--output`: Diretório para salvar rasters finais

## Etapas do Pipeline

1. **Download**: Baixa dados do GEE:
   - NDVI do Sentinel-2
   - Temperatura e precipitação do ERA5
   - Altitude (SRTM)
   - Uso do solo (MapBiomas)

2. **Organização**: Copia arquivos brutos para pasta intermediária

3. **Processamento**: 
   - Reprojeta para EPSG:4326
   - Reamostra para resolução uniforme (0.01°)
   - Alinha todas as camadas a uma grade mestra
   - Reamostragem bilinear para variáveis contínuas
   - Reamostragem nearest para variáveis categóricas

4. **Validação**: Gera mapas em PNG e metadados em CSV

## Estrutura do projeto

```
.
├── data/
│   ├── raw/          # Dados brutos do GEE
│   ├── interim/      # Dados intermediários
│   └── processed/    # Rasters finais alinhados
├── scripts/
│   ├── download_data.py        # Download GEE
│   ├── process_data.py         # Processamento raster
│   ├── generate_predictors.py  # Preditores extras
│   └── validate_outputs.py     # Validação
├── run_pipeline.py             # Orquestrador
├── config.yaml                 # Configuração
└── outputs/
    ├── maps/           # Mapas PNG
    └── metadata.csv    # Metadados dos rasters
```

## Variáveis Geradas

**Contínuas (reamostragem bilinear):**
- `ndvi_media_abr_ago`: NDVI médio (Sentinel-2)
- `ndvi_min_abr_ago`: NDVI mínimo
- `t2m_media_abr_ago`: Temperatura média (ERA5)
- `precipitacao_acumulada_abr_ago`: Precipitação acumulada
- `dias_geada_abr_ago`: Dias com geada
- `altitude`: Altitude (SRTM)

**Categóricas (reamostragem nearest):**
- `uso_do_solo`: Uso/cobertura do solo (MapBiomas)

## Observações

- A área deve ser informada como `Norte,Oeste,Sul,Leste` em graus (e.g., `-20,-58,-35,-43`)
- O CRS padrão é `EPSG:4326` (WGS84)
- Resolução alvo: 0.01° (~1 km no equador)
- Requer autenticação com Earth Engine
- Os rasters finais têm NoData = -9999 e compressão LZW

## Configuração

Edite `config.yaml` para ajustar:
- CRS alvo
- Resolução
- Lista de variáveis
