# ./.venv/bin/python
#
# Date  : 2026-12-09
# Author: THillairet
#
# ------------------------------------------------------
# Dépendances
# ------------------------------------------------------
import geopandas as gpd  # Gestion des données géospatiales
import numpy as np  # Gestion des tableaux et calculs numériques
import yaml  # Gestion des fichiers YAML
from tqdm import tqdm  # Barre de progression pour les boucles

from model4step.utils import *  # Utilitaires du projet model4step


# ------------------------------------------------------
# Fonction principale
# ------------------------------------------------------
def main(pop):
    print("-" * 90)
    print("1. GENERATION DES DEPLACEMENTS")
    print("Qui ?")
    print("-" * 90)
    with open("conf.yaml") as f:
        conf = yaml.safe_load(f)

    p_dep = conf["1_generation"]["p_dep"]

    print("Configuration de la génération des déplacements :")
    print(f"  p_dep = {p_dep}")
    print("-" * 90)

    gdf_pop = gpd.read_file(pop)  # Lecture des données de population géospatiales
    pop_tot = int(gdf_pop["ind"].sum())  # Nombre total d'individus
    print(f"Nombre total d'individus : {pop_tot}")

    np.random.seed(
        conf["global"]["seed"]
    )  # Initialisation de la graine pour la reproductibilité des tirages aléatoires
    deplacements = np.random.rand(
        pop_tot
    )  # Tirages aléatoires pour chaque individu, représentant la probabilité de déplacement

    dict_dep = {
        "idcar_1km": [],
        "idind": [],
        "geometry": [],
    }  # Dictionnaire pour stocker les informations sur les individus déplacés

    for idx, row in tqdm(
        gdf_pop.iterrows(), total=len(gdf_pop), desc="Génération des déplacements"
    ):  # Parcours de chaque cellule de population avec barre de progression
        population = int(row["ind"])  # Nombre d'individus dans la cellule courante
        n_ind = 0  # Compteur pour l'identifiant de l'individu dans la cellule courante
        for ind in range(
            population
        ):  # Parcours de chaque individu dans la cellule courante
            if (
                deplacements[idx] < p_dep
            ):  # Vérifie si l'individu se déplace en comparant le tirage aléatoire à la probabilité de déplacement
                dict_dep["idcar_1km"].append(
                    row["idcar_1km"]
                )  # Ajoute l'identifiant de la cellule de population
                dict_dep["idind"].append(
                    f"{row['idcar_1km']}.{n_ind}"
                )  # Ajoute l'identifiant de l'individu
                dict_dep["geometry"].append(
                    row["geometry"]
                )  # Ajoute la géométrie de l'individu déplacé
            n_ind += 1  # Incrémente le compteur d'individus dans la cellule courante

    gdf_dep = gpd.GeoDataFrame(
        dict_dep, geometry="geometry"
    )  # Création d'un GeoDataFrame à partir du dictionnaire des individus déplacés
    print("Nombre d'individus déplacés :", len(gdf_dep))
    gdf_dep.to_file(PROCESSED_DIR / "deplacements.gpkg")
    print("Fichier des déplacements généré :", PROCESSED_DIR / "deplacements.gpkg")
    print("-" * 90)
    print("Fin de la génération des déplacements")

    return gdf_dep


if __name__ == "__main__":
    try:
        pop_file = RAW_DIR / "pop.gpkg"
        gdf_dep = main(pop_file)
    except Exception as e:
        print(f"Erreur lors de l'exécution du script : {e}")
