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
def main(za, deplacements):
    print("-" * 90)
    print("2. DISTRIBUTION DES DESTINATIONS POUR CHAQUE DEPLACEMENT")
    print("Où ?")
    print("-" * 90)
    with open("conf.yaml") as f:
        conf = yaml.safe_load(f)

    categories_values = conf["2_distribution"]["categories_values"]
    k_distance = conf["2_distribution"]["k_distance"]
    k_importance = conf["2_distribution"]["k_importance"]
    NLook = conf["2_distribution"]["NLook"]

    print("Configuration de la distribution des destinations :")
    print(f"  categories_values = {categories_values}")
    print(f"  k_distance   = {k_distance}")
    print(f"  k_importance = {k_importance}")
    print(f"  NLook       = {NLook}")
    print("-" * 90)

    gdf_za = gpd.read_file(
        za
    )  # Lecture des zones d'activité depuis le fichier GeoPackage
    gdf_dep = gpd.read_file(
        deplacements
    )  # Lecture des déplacements depuis le fichier GeoPackage

    if (
        categories_values is None
    ):  # Initialisation des poids par catégorie si non définis
        categories_values = {}  # Dictionnaire pour stocker les poids par catégorie
        for key in gdf_za[
            "categorie"
        ].unique():  # Parcours des catégories uniques de ZA pour initialiser les poids
            categories_values[key] = 1 / len(
                gdf_za["categorie"].unique()
            )  # Poids initial uniforme pour chaque catégorie

    print("Distribution des poids par catégorie de ZA :")
    print(categories_values)

    np.random.seed(
        conf["global"]["seed"]
    )  # Fixation de la graine pour la reproductibilité des tirages aléatoires
    categories = np.random.choice(
        list(categories_values.keys()),
        size=len(gdf_dep),
        p=list(categories_values.values()),
    ).tolist()  # Sélection aléatoire d'une catégorie pour chaque déplacement

    gdf_dep["categorie"] = categories  # Attribution des catégories aux déplacements

    # Initialisation des colonnes pour stocker les informations sur le candidat sélectionné
    gdf_dep["selected_candidate_id"] = (
        None  # Colonne pour stocker l'ID du candidat sélectionné
    )
    gdf_dep["selected_candidate_geom"] = (
        None  # Colonne pour stocker la géométrie du candidat sélectionné
    )
    gdf_dep["selected_candidate_d"] = (
        None  # Colonne pour stocker la distance au candidat sélectionné
    )
    gdf_dep["selected_candidate_importance"] = (
        None  # Colonne pour stocker l'importance du candidat sélectionné
    )

    for _, obj in tqdm(
        gdf_dep.iterrows(), total=len(gdf_dep), desc="Distribution des destinations"
    ):
        geom = obj["geometry"]  # Récupération de la géométrie du déplacement actuel

        gdf_target = gdf_za[gdf_za["categorie"] == obj["categorie"]][
            ["id", "importance", "geometry"]
        ]  # Filtrage des ZA correspondant à la catégorie du déplacement actuel

        distances = gdf_target.geometry.distance(
            geom
        )  # Calcul des distances entre le déplacement et les ZA candidates

        candidates = gdf_target.loc[
            distances.nsmallest(NLook).index
        ].copy()  # Sélection des NLook ZA les plus proches

        candidates["distance"] = distances.loc[candidates.index]

        distances_candidates = candidates[
            "distance"
        ].to_numpy()  # Récupération des distances des candidats
        importance_candidates = candidates[
            "importance"
        ].to_numpy().astype(float)
        importance_candidates = np.nan_to_num(importance_candidates, nan=7)  # Récupération des valeurs d'importance des candidats
        
        poids = (k_importance * importance_candidates) + (
            1 / (k_distance * distances_candidates**2)
        )  # Calcul des poids combinant importance et distance

        proba = (
            poids / poids.sum()
        )  # Normalisation des poids pour obtenir des probabilités

        np.random.seed(
            conf["global"]["seed"]
        )  # Fixation de la graine pour la reproductibilité des tirages aléatoires
        candidat = np.random.choice(
            candidates.index, p=proba
        )  # Sélection aléatoire d'un candidat parmi les NLook les plus proches en fonction des probabilités calculées

        selected_candidate = candidates.loc[
            candidat
        ]  # Récupération des informations du candidat sélectionné

        gdf_dep.loc[_, "selected_candidate_id"] = selected_candidate[
            "id"
        ]  # Attribution de l'ID du candidat sélectionné
        gdf_dep.loc[_, "selected_candidate_geom"] = selected_candidate[
            "geometry"
        ]  # Attribution de la géométrie du candidat sélectionné
        gdf_dep.loc[_, "selected_candidate_d"] = float(
            selected_candidate["distance"]
        )  # Attribution de la distance au candidat sélectionné
        gdf_dep.loc[_, "selected_candidate_importance"] = selected_candidate[
            "importance"
        ]  # Attribution de l'importance du candidat sélectionné

    print(
        "Distance moyenne au candidat sélectionné :",
        gdf_dep["selected_candidate_d"].mean(),
    )  # Affichage de la distance moyenne au candidat sélectionné
    print(
        "Écart-type de la distance au candidat sélectionné :",
        gdf_dep["selected_candidate_d"].std(),
    )  # Affichage de l'écart-type de la distance au candidat sélectionné
    gdf_dep.to_file(PROCESSED_DIR / "deplacements.gpkg", driver="GPKG")
    print(
        "Fichier des déplacements mis à jour avec les destinations :",
        PROCESSED_DIR / "deplacements.gpkg",
    )
    print("-" * 90)
    print("Fin de la distribution des destinations")

    return gdf_dep


if __name__ == "__main__":
    try:
        dep_file = PROCESSED_DIR / "deplacements.gpkg"
        za_file = RAW_DIR / "za.gpkg"
        gdf_dep = main(za_file, dep_file)
    except Exception as e:
        print(f"Erreur lors de l'exécution du script : {e}")
