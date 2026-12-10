# Licences, dataset references and model sources

This file lists the terms under which the project's code, data and models are used and
redistributed. Dataset details come from `data/processed/catalogue.json` (fields `publisher`,
`licence`, `retrieved`, `dataset_version`, `raw_sha256`) and `configs/sources/<dataset_id>.toml`
(`resource_id`); library licences from the package metadata of the installed versions
(`requirements.lock.txt`).

## 1. Code

| Item | Licence |
| --- | --- |
| Repository code, configuration, prompts, tests and documentation | MIT (`LICENSE`, Copyright (c) 2026 Group 4, DS & AI Lab, Generative AI track) |
| Evaluation items, labels and reference files written by the team (`data/eval/`, `data/labels/`, `configs/reference/`) | MIT, as part of the repository |

## 2. Datasets

All 14 tables are published on the Open Government Data Platform India (data.gov.in) under the
**Government Open Data License - India (GODL-India)**, https://www.data.gov.in/Godl. The licence
permits use, adaptation and redistribution, including commercial use, with attribution to the
data provider; it excludes data the provider is not authorised to license and carries no
warranty. Attribution in this project: every answer names the publisher, the table and the
version in its evidence panel and provenance report.

Raw files are not committed (`data/raw/` is git-ignored); they are downloaded by
`python scripts/download_raw.py` and verified against the SHA-256 values in `data/MANIFEST.md`.
Processed Parquet files (`data/processed/`) are derived works under the same licence.

| Dataset id | Title | Publisher (as cited) | data.gov.in resource | Retrieved | Version | Raw SHA-256 (prefix) |
| --- | --- | --- | --- | --- | --- | --- |
| `plfs_state_ur_usual_status` | PLFS unemployment rate (%), usual status (ps+ss), persons aged 15+, by State/UT | Ministry of Statistics and Programme Implementation (Rajya Sabha answer) | `d038e512-231e-4adb-bbb7-a3f95102d18a` | 2026-10-23 | 1.0.0+1c1b78de | `1c1b78de7d20` |
| `plfs_lfpr_urban_state` | PLFS labour force participation rate (%), current weekly status, urban, by State/UT, 2023-24 | Ministry of Statistics and Programme Implementation (Rajya Sabha answer) | `67634139-cc72-4f90-a82f-d2b9b22488dc` | 2026-11-05 | 1.0.0+3e347b0b | `3e347b0ba51f` |
| `imd_subdivision_monthly_rainfall` | IMD rainfall (mm) by month, season and year, 36 sub-divisions, 1901-2017 | India Meteorological Department, Ministry of Earth Sciences | `8e0bd482-4aba-4d99-9cb9-ff124f6f1c2f` | 2026-10-23 | 1.0.0+f655f42e | `f655f42e6720` |
| `imd_district_rainfall_normals` | IMD normal rainfall (mm) by district, 1951-2000 average | India Meteorological Department, Ministry of Earth Sciences | `d0419b03-b41b-4226-b48b-0bc92bf139f8` | 2026-11-05 | 1.0.0+18e47de2 | `18e47de2a059` |
| `ncrb_violent_crimes_state` | NCRB violent crimes (incidence) by State/UT, 2021-2023 | National Crime Records Bureau | `214f1ee4-8a12-4d81-bc8a-e95cd0e57a27` | 2026-11-17 | 1.0.0+a106fe32 | `a106fe328b5f` |
| `ncrb_annual_crime_statistics` | NCRB national crime incidence and rates, 2022-2024 (CII 2024 Table 1.1(ii)) | National Crime Records Bureau | Catalogue download (no resource id) | 2026-10-29 | 1.0.0+c04a05dd | `c04a05dd3359` |
| `cpi_all_india` | Consumer Price Index (base 2012 = 100), All India, by item group and month, 2013-2023 | National Statistics Office, Ministry of Statistics and Programme Implementation | `2a6edbfb-b416-48db-9183-645be023f757` | 2026-11-05 | 1.0.0+5eff4272 | `5eff4272f872` |
| `gsdp_per_capita_state` | Per capita GSDP (rupees) at current prices, 28 States, 2019-20 to 2023-24 | Rajya Sabha answer (Session 265) | `af17f25b-3bdf-4eeb-b3e3-b0fc93df16a7` | 2026-11-05 | 1.0.0+6d28ac4c | `6d28ac4c1aa8` |
| `msp_crops` | Minimum support prices (rupees per quintal), 24 crops, 2013-14 to 2024-25 | Department of Agriculture and Farmers Welfare (Rajya Sabha answer) | `82e89d31-2208-4be0-babd-2286a4d9110b` | 2026-11-05 | 1.0.0+209586a3 | `209586a358cf` |
| `mandi_daily_prices` | Mandi daily minimum, maximum and modal prices (INR per quintal), one-day snapshot | Directorate of Marketing and Inspection (AGMARKNET) | `9ef84268-d588-465a-a308-a864a43d0070` | 2026-10-29 | 1.0.0+6f5bb19d | `6f5bb19d0814` |
| `srs_imr_state` | Infant mortality rate, Sample Registration System, by State/UT, 2015-2019 | Office of the Registrar General of India (Rajya Sabha answer) | `d64574ca-33b9-4108-bd90-b3de1edd82a8` | 2026-11-03 | 1.0.0+6cd4d712 | `6cd4d7123cb8` |
| `nfhs5_district_indicators` | NFHS-5 district factsheet indicators, 2019-2021 | International Institute for Population Sciences and Ministry of Health and Family Welfare | `cf80173e-fece-439d-a0b1-6e9cb510593d` | 2026-10-29 | 1.0.1+de06b72f | `de06b72f241f` |
| `nfhs5_state_factsheet` | NFHS-5 State/UT factsheet indicators (total, urban, rural), 2019-2021 | International Institute for Population Sciences and Ministry of Health and Family Welfare | `7c568619-b9b4-40bb-b563-68c28c27a6c1` | 2026-11-05 | 1.1.2+03e7cb0f | `03e7cb0fff36` |
| `crop_production_district` | Area and production of crops by district, season and crop year, 1997-98 to 2015-16 | Directorate of Economics and Statistics, Ministry of Agriculture and Farmers Welfare | `35be999b-0208-4354-b557-f6ca9a5355de` | 2026-11-17 | 1.0.0+c0b2e3b0 | `c0b2e3b0fb66` |

Resource pages: `https://www.data.gov.in/resource/<resource id>`. Full hashes: `data/MANIFEST.md`.

### Reference lists

| File | Source |
| --- | --- |
| `configs/reference/imd_subdivisions.csv` | IMD sub-division names from the rainfall table; State membership from the IMD sub-division definitions (source URL per row) |
| `configs/reference/regions.csv` | North Eastern Council Act, 1971 (as amended, 2002); States Reorganisation Act, 1956, Section 15 (Zonal Councils, Ministry of Home Affairs); Official Languages (Use for Official Purposes of the Union) Rules, 1976 (Region A); First Schedule to the Constitution of India (Union Territories); source per row |
| `configs/reference/state_abbreviations.csv` | ISO 3166-2:IN subdivision codes and common usage; evidence per row |
| `configs/reference/units.csv` | Units as published; bale weights (cotton 170 kg, jute and mesta 180 kg) from the crop production statistics of the Ministry of Agriculture and Farmers Welfare |

## 3. Models and hosted services

| Component | Role in the project | Source | Licence or terms |
| --- | --- | --- | --- |
| Kev-0.8B (`jaredpalmer/kev-0.8b`, revision `bf75a6a8...`) | Base of the fine-tuned decision model (domain decision `ep3_s2`; joint tool and domain runs) | Hugging Face Hub | Apache-2.0 (model card); fine-tuned adapters in this project follow the same licence |
| Qwen base model of Kev | Language backbone inside Kev | Alibaba Qwen team, via Kev | Apache-2.0 |
| Laya (`laya` package 0.4.23, ModernBERT backbone) | Comparator decision model in the matched fine-tuning protocol | PyPI and Hugging Face Hub | Apache-2.0 (package metadata) |
| `BAAI/bge-small-en-v1.5` | Sentence embeddings for catalogue and example retrieval | Hugging Face Hub | MIT |
| Jev (`jev-latest`) | Hosted decision model: tool routing, standby for the domain decision, verification signal | TypeSafe AI API | Provider's terms of service; outputs used for routing and as a reference row; use of its outputs as training labels was not relied on |
| Gemini (`gemini-3.5-flash-lite`) on Vertex AI | Hosted LLM: intent, SQL, narration, clarifying questions; GEPA prompt optimisation | Google Cloud | Google Cloud Service Specific Terms and Generative AI terms |

Fine-tuned checkpoints (`models/checkpoints/`) are not committed; their training records and
hashes are in `models/registry.json` and `outputs/reports/kev_runs/`.

## 4. Third-party libraries

Runtime and evaluation libraries are permissively licensed (MIT, BSD-3-Clause or Apache-2.0):
pydantic, DuckDB, sqlglot, pyarrow, pandas, pandera, LangGraph, httpx, FastAPI, uvicorn,
sse-starlette, pgvector, PyYAML, sentence-transformers, DSPy, GEPA, PyTorch, transformers,
scikit-learn, SciPy. Matplotlib uses the PSF-based Matplotlib licence.

`psycopg` (Postgres driver) is licensed under LGPL-3.0. It is installed unmodified as a separate
package and imported dynamically, which the LGPL permits for software under another licence.

Container images: `caddy:2-alpine` (Apache-2.0) and `pgvector/pgvector:pg16` (PostgreSQL
Licence and pgvector's PostgreSQL-style licence).

## 5. Citations

- Open Government Data Platform India. *Government Open Data License - India*.
  https://www.data.gov.in/Godl
- International Institute for Population Sciences (IIPS) and ICF. *National Family Health Survey
  (NFHS-5), 2019-21*. Ministry of Health and Family Welfare, Government of India.
- Ministry of Statistics and Programme Implementation. *Periodic Labour Force Survey (PLFS)*
  and *Consumer Price Index (base 2012 = 100)*. National Statistics Office.
- India Meteorological Department. *Sub-divisional monthly rainfall, 1901-2017* and *District-wise
  normal rainfall, 1951-2000*. Ministry of Earth Sciences.
- National Crime Records Bureau. *Crime in India*. Ministry of Home Affairs.
- Office of the Registrar General of India. *Sample Registration System Bulletins*.
- Directorate of Economics and Statistics. *Crop production statistics*. Ministry of Agriculture
  and Farmers Welfare.
- Directorate of Marketing and Inspection. *AGMARKNET daily mandi prices*.
- Xiao, S., Liu, Z., Zhang, P., and Muennighoff, N. (2023). *C-Pack: Packaged Resources To Advance
  General Chinese Embedding* (BGE models). arXiv:2309.07597.
- Agrawal, L. A., et al. (2025). *GEPA: Reflective Prompt Evolution Can Outperform Reinforcement
  Learning*. arXiv:2507.19457.
- Khattab, O., et al. (2024). *DSPy: Compiling Declarative Language Model Calls into
  Self-Improving Pipelines*. ICLR 2024.
