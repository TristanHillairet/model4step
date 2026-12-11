"""Fonctions utilitaires."""

from pathlib import Path

# Racine du projet
ROOT_DIR = Path(__file__).resolve().parents[2]

# Répertoires de données
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
OUTPUT_DIR = ROOT_DIR / "outputs"

# Données FILOSOFI INSEE
FILOSOFI_MET_POPULATION = RAW_DIR / "carreaux_200m_met.gpkg"
FILOSOFI_MART_POPULATION = RAW_DIR / "carreaux_200m_mart.gpkg"
FILOSOFI_REUN_POPULATION = RAW_DIR / "carreaux_200m_reun.gpkg"

# Service WFS IGN
IGN_WFS_URL = "https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0"
