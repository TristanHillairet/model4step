# ./.venv/bin/python
#
# Date  : 2026-12-09
# Author: THillairet
#
# ------------------------------------------------------
# Dépendances
# ------------------------------------------------------
import geopandas as gpd  # Bibliothèque pour la manipulation de données géospatiales
import numpy as np  # Bibliothèque pour le calcul scientifique
import yaml  # Gestion des fichiers YAML
from tqdm import tqdm  # Barre de progression pour les boucles longues

from model4step.fonctions import (
    distribution_modale,  # Import de la fonction de distribution modale
)
from model4step.utils import *  # Utilitaires du projet model4step


# ------------------------------------------------------
# Fonction principale
# ------------------------------------------------------
def main(dep):
    print("-" * 90)
    print("3. DETERMINATION DU CHOIX MODAL POUR CHAQUE DEPLACEMENT")
    print("Comment ?")
    print("-" * 90)
    with open("conf.yaml") as f:
        conf = yaml.safe_load(f)

    # Le choix modal est fait selon une distribution de probabilité
    # logarithmique comme suit :
    # f(x) = 0.5 + pente * log(x / seuil)
    # quand x = seuil f(x) = 0.5
    seuil = conf["3_choix_modal"][
        "seuil"
    ]  # Distance en mètres ou le choix modal est de 0.5
    pente = conf[
        "3_choix_modal"
    ][
        "pente"
    ]  # Pente pour le choix modal (influence la rapidité du changement de probabilité avec la distance)

    print("Configuration du choix modal :")
    print(f"Seuil : {seuil}")
    print(f"Pente : {pente}")
    print("-" * 90)

    gdf_offre = gpd.read_file(
        dep
    )  # Lecture des déplacements depuis le fichier GeoPackage
    dep_tot = len(gdf_offre)  # Nombre total de déplacements
    print("Nombre total de déplacements initial:", dep_tot)

    np.random.seed(
        conf["global"]["seed"]
    )  # Initialisation de la graine pour la reproductibilité des tirages aléatoires
    modalites = np.random.rand(
        dep_tot
    )  # Génération de modalités aléatoires pour chaque déplacement

    rmv_idx = []  # Liste des indices des déplacements à supprimer
    for idx, row in tqdm(
        gdf_offre.iterrows(), total=dep_tot, desc="Calcul du choix modal"
    ):  # Parcours des déplacements avec barre de progression
        mode = distribution_modale(
            float(row["selected_candidate_d"]), seuil, pente
        )  # Calcul de la probabilité modale
        if (
            modalites[idx] >= mode
        ):  # Vérification si la modalité aléatoire dépasse la probabilité modale
            rmv_idx.append(
                idx
            )  # Ajout de l'indice à la liste des déplacements à supprimer

    gdf_mode = gdf_offre.drop(index=rmv_idx)  # Suppression des déplacements non retenus
    print(
        "Nombre total de déplacements en voiture:", len(gdf_mode)
    )  # Affichage du nombre de déplacements restants après filtrage
    gdf_mode.to_file(PROCESSED_DIR / "deplacements.gpkg", driver="GPKG")
    print("Déplacements enregistrés dans :", PROCESSED_DIR / "deplacements.gpkg")
    print("-" * 90)
    print("Fin de la détermination du choix modal")

    return gdf_mode  # Retourne le GeoDataFrame des déplacements en voiture

if __name__ == "__main__":
    try:
        dep_file = PROCESSED_DIR / "deplacements.gpkg"
        gdf_dep = main(dep_file)
    except Exception as e:
        print(f"Erreur lors de l'exécution du script : {e}")