# ./.venv/bin/python
#
# Date  : 2026-12-09
# Author: THillairet
#
# ------------------------------------------------------
# Dépendances
# ------------------------------------------------------
import geopandas as gpd  # Importation de GeoPandas pour la manipulation de données géospatiales
import networkx as nx  # Importation de NetworkX pour la manipulation de graphes
import numpy as np  # Importation de NumPy pour les opérations numériques sur les tableaux
from scipy.spatial import (
    cKDTree,  # Importation de cKDTree pour les recherches rapides dans l'espace
)
from shapely import (
    wkt,  # Importation de la fonction wkt pour manipuler les géométries WKT
)
from tqdm import (
    tqdm,  # Importation de tqdm pour afficher des barres de progression dans les notebooks
)

from model4step.fonctions import (
    snap_to_grid,  # Importation de la fonction snap_to_grid pour ajuster les coordonnées sur une grille
)
from model4step.utils import *  # Importation des utilitaires du module model4step


# ------------------------------------------------------
# Fonction principale
# ------------------------------------------------------
def main(dep, routes):
    print("-" * 90)
    print("4. AFFECTATION DES TRAJETS ET CALCULS DES COUTS")
    print("-" * 90)

    gdf_routes = gpd.read_file(
        routes
    )  # Lecture des déplacements en voiture depuis le fichier GPKG
    gdf_deplacements = gpd.read_file(
        dep
    )  # Lecture des déplacements depuis le fichier GPKG

    G = (
        nx.MultiDiGraph()
    )  # Création d'un graphe orienté multi-arêtes pour représenter le réseau routier

    for idx, row in tqdm(
        gdf_routes.iterrows(), total=len(gdf_routes), desc="Création du graphe"
    ):
        geom = row.geometry  # Récupération de la géométrie de la route

        start = snap_to_grid(
            geom.coords[0]
        )  # Récupération du point de départ de la route
        end = snap_to_grid(
            geom.coords[-1]
        )  # Récupération du point d'arrivée de la route

        if (
            row["vitesse_moyenne_vl"] is None or row["vitesse_moyenne_vl"] == 0.0
        ):  # Vérification de la validité de la vitesse moyenne
            continue

        G.add_node(
            start, x=start[0], y=start[1], z=start[2]
        )  # Ajout du nœud de départ au graphe

        G.add_node(
            end, x=end[0], y=end[1], z=end[2]
        )  # Ajout du nœud d'arrivée au graphe

        if (
            row["sens_de_circulation"] == "Sens direct"
        ):  # Vérification si la route est à sens direct
            G.add_edge(
                start,
                end,
                route_id=row["id"],
                geometry=geom,
                weight=3.6
                * geom.length
                / float(
                    row["vitesse_moyenne_vl"]
                ),  # Calcul du poids de l'arête en fonction de la longueur et de la vitesse moyenne
                n_voies=int(row["nombre_de_voies"]),
                n_uses=0,
                congestion=0,
            )  # Ajout de l'arête dans le sens direct
            continue
        elif (
            row["sens_de_circulation"] == "Sens inverse"
        ):  # Vérification si la route est à sens inverse
            G.add_edge(
                end,
                start,
                route_id=row["id"],
                geometry=geom,
                weight=3.6
                * geom.length
                / float(
                    row["vitesse_moyenne_vl"]
                ),  # Calcul du poids de l'arête en fonction de la longueur et de la vitesse moyenne
                n_voies=int(row["nombre_de_voies"]),
                n_uses=0,
                congestion=0,
            )  # Ajout de l'arête dans le sens inverse
            continue
        else:  # Cas où la route est à double sens
            G.add_edge(
                start,
                end,
                route_id=row["id"],
                geometry=geom,
                weight=3.6
                * geom.length
                / float(
                    row["vitesse_moyenne_vl"]
                ),  # Calcul du poids de l'arête en fonction de la longueur et de la vitesse moyenne
                n_voies=int(row["nombre_de_voies"]),
                n_uses=0,
                congestion=0,
            )  # Ajout de l'arête dans le sens direct
            G.add_edge(
                end,
                start,
                route_id=row["id"],
                geometry=geom,
                weight=3.6
                * geom.length
                / float(
                    row["vitesse_moyenne_vl"]
                ),  # Calcul du poids de l'arête en fonction de la longueur et de la vitesse moyenne
                n_voies=int(row["nombre_de_voies"]),
                n_uses=0,
                congestion=0,
            )  # Ajout de l'arête dans le sens inverse

    nodes = G.nodes  # Récupération des nœuds du graphe
    coords = np.array(nodes)  # Conversion des nœuds en tableau NumPy

    tree = cKDTree(
        np.delete(
            coords, 2, axis=1
        )  # Suppression de la troisième dimension (z) pour la recherche dans l'espace 2D
    )  # Création d'un arbre cKDTree pour les recherches rapides dans l'espace 2D des nœuds

    gdf_deplacements["node_dep_id"] = None  # Identifiant du nœud de départ
    gdf_deplacements["node_dep_d"] = None  # Distance au nœud de départ

    gdf_deplacements["node_arr_id"] = None  # Identifiant du nœud d'arrivée
    gdf_deplacements["node_arr_d"] = None  # Distance au nœud d'arrivée

    gdf_deplacements["shortest_path"] = (
        None  # Chemin le plus court entre les nœuds de départ et d'arrivée
    )

    gdf_deplacements["cost"] = None  # Coût du chemin le plus court

    for idx, row in tqdm(
        gdf_deplacements.iterrows(),
        total=len(gdf_deplacements),
        desc="Affectation des déplacements",
    ):
        point_dep = row["geometry"]  # Point de départ du déplacement

        distance_dep, id_dep = tree.query(
            [point_dep.x, point_dep.y], k=1
        )  # Recherche du nœud le plus proche du point de départ dans l'arbre cKDTree

        gdf_deplacements.loc[idx, "node_dep_id"] = (
            id_dep  # Mise à jour de l'identifiant du nœud de départ
        )
        gdf_deplacements.loc[idx, "node_dep_d"] = (
            distance_dep  # Mise à jour de la distance au nœud de départ
        )

        node_dep = list(nodes)[
            id_dep
        ]  # Récupération du nœud de départ correspondant à l'identifiant trouvé

        point_arr = wkt.loads(
            row["selected_candidate_geom"]
        )  # Point d'arrivée du déplacement

        distance_arr, id_arr = tree.query(
            [point_arr.x, point_arr.y], k=1
        )  # Recherche du nœud le plus proche du point d'arrivée dans l'arbre cKDTree

        gdf_deplacements.loc[idx, "node_arr_id"] = (
            id_arr  # Mise à jour de l'identifiant du nœud d'arrivée
        )
        gdf_deplacements.loc[idx, "node_arr_d"] = (
            distance_arr  # Mise à jour de la distance au nœud d'arrivée
        )

        node_arr = list(nodes)[
            id_arr
        ]  # Récupération du nœud d'arrivée correspondant à l'identifiant trouvé

        try:
            path = nx.shortest_path(
                G, node_dep, node_arr, weight="weight"
            )  # Calcul du chemin le plus court entre le nœud de départ et le nœud d'arrivée
            gdf_deplacements.loc[idx, "shortest_path"] = (
                path  # Mise à jour du chemin le plus court dans le GeoDataFrame
            )

            cost = 0  # Initialisation du coût du chemin le plus court
            for i in range(
                len(path) - 1
            ):  # Parcours des arêtes du chemin le plus court
                start = path[i]  # Nœud de départ de l'arête
                end = path[i + 1]  # Nœud d'arrivée de l'arête
                data = G.get_edge_data(
                    start, end
                )[
                    0
                ]  # Récupération des données de l'arête entre le nœud de départ et le nœud d'arrivée

                w = data["weight"]  # Poids de l'arête
                n_voies = data["n_voies"]  # Nombre de voies de l'arête

                cost += data[
                    "weight"
                ]  # Ajout du poids de l'arête au coût total du chemin le plus court

                G[start][end][0]["n_uses"] += (
                    1  # Incrémentation du nombre d'utilisations de l'arête
                )

            gdf_deplacements.loc[idx, "cost"] = (
                cost  # Mise à jour du coût du chemin le plus court dans le GeoDataFrame
            )
        except nx.NetworkXNoPath:
            gdf_deplacements.loc[idx, "shortest_path"] = (
                None  # Aucun chemin trouvé entre le nœud de départ et le nœud d'arrivée
            )
            gdf_deplacements.loc[idx, "cost"] = (
                None  # Aucun coût calculé car aucun chemin trouvé
            )

    # Dictionnaire : nœud -> numéro de composante
    node_strong_component = {}
    node_weak_component = {}

    for i, component in enumerate(nx.strongly_connected_components(G)):
        for node in component:
            node_strong_component[node] = i

    # Attribuer le numéro de composante à chaque edge
    for u, v, data in G.edges(data=True):
        data["strong_component"] = node_strong_component[u]

    for i, component in enumerate(nx.weakly_connected_components(G)):
        for node in component:
            node_weak_component[node] = i

    # Attribuer le numéro de composante à chaque edge
    for u, v, data in G.edges(data=True):
        data["weak_component"] = node_weak_component[u]

    for u, v, data in G.edges(data=True):  # Calcul de la congestion pour chaque arête
        try:
            data["congestion"] = (
                data["n_uses"] / data["n_voies"]
            )  # Calcul de la congestion comme le ratio du nombre d'utilisations sur le nombre de voies
        except ZeroDivisionError:
            data["congestion"] = (
                0  # Si le nombre de voies est nul, la congestion est définie à 0
            )

    gdf_routes["strong_component"] = (
        None  # Initialisation de la colonne des composantes fortement connexes
    )
    gdf_routes["weak_component"] = (
        None  # Initialisation de la colonne des composantes faiblement connexes
    )
    gdf_routes["congestion"] = 0.0  # Initialisation de la colonne de congestion
    for u, v, data in tqdm(
        G.edges(data=True), total=G.number_of_edges(), desc="Updating gdf_routes"
    ):
        route_id = data[
            "route_id"
        ]  # Récupération de l'identifiant de la route correspondant à l'arête
        gdf_routes.loc[gdf_routes["id"] == route_id, "congestion"] = data[
            "congestion"
        ]  # Mise à jour de la congestion pour la route correspondante
        gdf_routes.loc[gdf_routes["id"] == route_id, "strong_component"] = data[
            "strong_component"
        ]  # Mise à jour de la composante fortement connexe pour la route correspondante
        gdf_routes.loc[gdf_routes["id"] == route_id, "weak_component"] = data[
            "weak_component"
        ]  # Mise à jour de la composante faiblement connexe pour la route correspondante

    gdf_deplacements["cost"] = gdf_deplacements["cost"].astype(
        float
    )  # Conversion en float pour les calculs
    gdf_deplacements["selected_candidate_d"] = gdf_deplacements[
        "selected_candidate_d"
    ].astype(float)  # Conversion en float pour les calculs

    gdf_deplacements[gdf_deplacements["cost"].notna()].dissolve(
        by="idcar_1km",
        aggfunc={"idind": "count", "selected_candidate_d": "mean", "cost": "mean"},
    ).to_file(OUTPUT_DIR / "pop_output.gpkg")  # Export des zones avec coût calculé

    gdf_deplacements[gdf_deplacements["cost"].isna()].dissolve(
        by="idcar_1km",
        aggfunc={"idind": "count", "selected_candidate_d": "mean", "cost": "mean"},
    ).to_file(OUTPUT_DIR / "pop_error_calc.gpkg")  # Export des zones avec coût manquant

    gdf_deplacements_za = (
        gdf_deplacements.copy()
    )  # Création d'une copie pour les zones d'affectation
    gdf_deplacements_za["geometry"] = gdf_deplacements_za[
        "selected_candidate_geom"
    ].apply(wkt.loads)  # Conversion des géométries WKT en objets géométriques
    gdf_deplacements_za.drop(
        columns=["selected_candidate_geom"], inplace=True
    )  # Suppression de la colonne WKT après conversion

    gdf_deplacements_za[gdf_deplacements_za["cost"].notna()].dissolve(
        by="selected_candidate_id",
        aggfunc={
            "categorie": "first",
            "idind": "count",
            "selected_candidate_d": "mean",
            "cost": "mean",
        },
    ).to_file(OUTPUT_DIR / "za_output.gpkg")  # Export des zones avec coût calculé

    gdf_deplacements_za[gdf_deplacements_za["cost"].isna()].dissolve(
        by="selected_candidate_id",
        aggfunc={
            "categorie": "first",
            "idind": "count",
            "selected_candidate_d": "mean",
            "cost": "mean",
        },
    ).to_file(OUTPUT_DIR / "za_error_calc.gpkg")  # Export des zones avec coût manquant

    gdf_routes.to_file(
        OUTPUT_DIR / "congestion.gpkg", driver="GPKG"
    )  # Export des routes avec congestion
    nx.write_gml(G, OUTPUT_DIR / "Graph.gml")

    print("Export des résultats terminé.")
    print("Fichiers exportés :")
    print(f"  - {OUTPUT_DIR / 'pop_output.gpkg'}")
    print(f"  - {OUTPUT_DIR / 'pop_error_calc.gpkg'}")
    print(f"  - {OUTPUT_DIR / 'za_output.gpkg'}")
    print(f"  - {OUTPUT_DIR / 'za_error_calc.gpkg'}")
    print(f"  - {OUTPUT_DIR / 'congestion.gpkg'}")
    print(f"  - {OUTPUT_DIR / 'Graph.gml'}")
    print("-" * 90)
    print("Fin de l'export des résultats.")


if __name__ == "__main__":
    try:
        dep_file = PROCESSED_DIR / "deplacements.gpkg"
        routes_file = RAW_DIR / "routes.gpkg"
        main(dep_file, routes_file)  # Assuming the main function is called 'main'
    except Exception as e:
        print(f"Une erreur est survenue : {e}")
