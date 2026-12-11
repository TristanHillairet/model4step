# ./.venv/bin/python
#
# Date  : 2026-12-09
# Author: THillairet
#
# ------------------------------------------------------
# Dépendances
# ------------------------------------------------------
import argparse  # Gestion des arguments en ligne de commande
import threading  # Gestion des threads pour l'animation de chargement
import time  # Gestion du temps et des délais
from io import BytesIO  # Gestion des flux de données en mémoire

import geopandas as gpd  # Gestion des données géospatiales
import pandas as pd  # Manipulation des données tabulaires
import requests  # Requêtes HTTP pour récupérer les données route IGN
from lxml import etree  # Manipulation XML (filtre OGC pour WFS)
from pyproj import Transformer  # Transformation de coordonnées

from model4step.fonctions import *  # Fonctions utilitaires du projet model4step
from model4step.utils import *  # Utilitaires du projet model4step
# ------------------------------------------------------
# Parser
# ------------------------------------------------------
def parse_args():
    parser = argparse.ArgumentParser(
        description="Initialisation des données pour model4step à partir d'une emprise geojson"
    )
    # Ajout des arguments ici, par exemple :
    parser.add_argument(
        "-in", "--geojson", type=str, help="Chemin vers le fichier d'entrée .geojson"
    )
    parser.add_argument(
        "-res",
        "--resolution",
        type=str,
        help="Résolution pour l'agrégation de la population (200m / 1km)",
    )
    parser.add_argument(
        "-imp",
        "--importance",
        type=int,
        help="Nombre de niveaux d'importance de routes (entre 1 et 6)",
    )
    return parser.parse_args()


# ------------------------------------------------------
# Fonction principale
# ------------------------------------------------------
def main(args=None):
    stop_event = threading.Event()
    thread = None
    print("-" * 90)
    print("INITIALISATION DES DONNÉES MODEL4STEP")
    print("-" * 90)
    # Récupération des arguments et définition des valeurs par défaut si nécessaire
    args = parse_args() if args is None else args
    file = (
        args.geojson if args.geojson else f"{RAW_DIR}/default.geojson"
    )  # Chemin vers le fichier GeoJSON contenant l'emprise géographique
    resolution = (
        args.resolution if args.resolution else "1km"
    )  # Résolution pour l'agrégation de la population
    importance = (
        args.importance if args.importance else 4
    )  # Nombre de niveaux d'importance pour le filtre attributaire
    timestamp = time.strftime("%Y%m%d-%H%M%S", time.localtime())  # Timestamp actuel
    print("PARAMETERS:")
    print(f"  GeoJSON file: {file}")
    print(f"  Resolution: {resolution}")
    print(f"  Importance: {importance}")
    print(f"  Timestamp: {timestamp}")
    print("-" * 90)
    start_animation(stop_event, message="Lecture du fichier GeoJSON")
    try:
        emprise = gpd.read_file(
            file
        )  # Lecture du fichier GeoJSON contenant l'emprise géographique

        crs = emprise.crs  # Système de coordonnées de l'emprise
        bbox = tuple(emprise.total_bounds)  # Bbox de l'emprise (minx, miny, maxx, maxy)
    except Exception as e:
        print(f"Erreur lors de la lecture du fichier GeoJSON: {e}")
        exit(1)
    stop_animation(stop_event)
    print(f"Emprise CRS: {crs}")
    print(f"Emprise BBox: {bbox}")
    print("-" * 90)
    start_animation(stop_event, message="Initialisation des données de Population")
    if crs == "EPSG:2154":
        pop = gpd.read_file(
            FILOSOFI_MET_POPULATION,  # Fichier contenant la population métropolitaine
            bbox=bbox,  # Bbox de l'emprise géographique
            columns=[
                "idcar_200m",
                "idcar_1km",
                "ind",
            ],  # Colonnes à charger pour la population métropolitaine
        )  # Lecture du fichier GeoJSON pour la population métropolitaine
        print(f"Population chargée pour CRS {crs}, Métropole")
    elif crs == "EPSG:2975":
        pop = gpd.read_file(
            FILOSOFI_REUN_POPULATION,  # Fichier contenant la population de La Réunion
            bbox=bbox,  # Bbox de l'emprise géographique
            columns=[
                "idcar_200m",
                "idcar_1km",
                "ind",
            ],  # Colonnes à charger pour la population de La Réunion
        )  # Lecture du fichier GeoJSON pour la population de La Réunion
        print(f"Population chargée pour CRS {crs}, Réunion")
    elif crs == "EPSG:5490":
        pop = gpd.read_file(
            FILOSOFI_MART_POPULATION,  # Fichier contenant la population de Martinique & Guadeloupe
            bbox=bbox,  # Bbox de l'emprise géographique
            columns=[
                "idcar_200m",
                "idcar_1km",
                "ind",
            ],  # Colonnes à charger pour la population de Martinique & Guadeloupe
        )  # Lecture du fichier GeoJSON pour la population de Martinique & Guadeloupe
        print(f"Population chargée pour CRS {crs}, Martinique & Guadeloupe")
    else:  # Gestion des CRS non supportés
        raise ValueError(
            f"CRS {crs} not supported, must be projected (EPSG:2154, EPSG:2975, EPSG:5490)"
        )

    if resolution == "1km":
        pop = (
            pop[["idcar_1km", "ind", "geometry"]]
            .dissolve(by="idcar_1km", aggfunc={"ind": "sum"})
            .reset_index()
        )
        print(f"Population agrégée pour la résolution {resolution}")
    elif resolution == "200m":
        pop = pop[["idcar_200m", "ind", "geometry"]]
        print(f"Population agrégée pour la résolution {resolution}")
    else:
        raise ValueError(
            f"Resolution {resolution} not supported, must be '1km' or '200m'"
        )

    pop["centroid"] = (
        pop.geometry.representative_point()
    )  # Calcul du centroïde de chaque polygone
    pop.set_geometry(
        "centroid", inplace=True
    )  # Définition de la géométrie sur les centroïdes
    stop_animation(stop_event)
    print(f"Population totale chargée : {pop['ind'].sum()}")
    pop.drop(columns=["geometry"]).to_file(RAW_DIR / "pop.gpkg")
    print(f"Population sauvegardée dans {RAW_DIR / 'pop.gpkg'}")
    print("-" * 90)
    start_animation(stop_event, message="Initialisation des données routières")
    # Transformation de la bbox de l'emprise géographique vers le système de coordonnées WGS84 (EPSG:4326)
    if crs == "EPSG:2154":  # Transformation de l'emprise de la métropole vers WGS84
        transformer = Transformer.from_crs("EPSG:2154", "EPSG:4326", always_xy=True)
    elif crs == "EPSG:2975":  # Transformation de l'emprise de La Réunion vers WGS84
        transformer = Transformer.from_crs("EPSG:2975", "EPSG:4326", always_xy=True)
    elif (
        crs == "EPSG:5490"
    ):  # Transformation de l'emprise de Martinique & Guadeloupe vers WGS84
        transformer = Transformer.from_crs("EPSG:5490", "EPSG:4326", always_xy=True)
    else:  # Gestion des CRS non supportés pour la transformation vers WGS84
        raise ValueError(f"CRS {crs} not supported for transformation to WGS84")

    xmin_wgs84, ymin_wgs84 = transformer.transform(
        bbox[0], bbox[1]
    )  # Transformation du coin inférieur gauche de la bbox vers WGS84
    xmax_wgs84, ymax_wgs84 = transformer.transform(
        bbox[2], bbox[3]
    )  # Transformation du coin supérieur droit de la bbox vers WGS84

    # Création du filtre XML pour la requête WFS avec un filtre attributaire et spatial

    ns = "http://www.opengis.net/fes/2.0"  # Namespace pour le filtre FES 2.0

    filtre = etree.Element(
        f"{{{ns}}}Filter", nsmap={"fes": ns}
    )  # Création de l'élément racine du filtre FES 2.0

    and_elem = etree.SubElement(
        filtre, f"{{{ns}}}And"
    )  # Élément And pour combiner les filtres attributaire et spatial
    or_elem = etree.SubElement(
        and_elem, f"{{{ns}}}Or"
    )  # Élément Or pour le filtre attributaire sur l'importance

    for i in range(
        importance
    ):  # Création des filtres attributaires pour chaque niveau d'importance
        equal = etree.SubElement(
            or_elem, f"{{{ns}}}PropertyIsEqualTo"
        )  # Filtre pour un niveau d'importance spécifique
        etree.SubElement(
            equal, f"{{{ns}}}ValueReference"
        ).text = "importance"  # Référence à l'attribut d'importance
        etree.SubElement(equal, f"{{{ns}}}Literal").text = str(
            i + 1
        )  # Valeur de l'importance à comparer

    # Filtre spatial pour la bbox
    bbox_elem = etree.SubElement(
        and_elem, f"{{{ns}}}BBOX"
    )  # Élément BBOX pour le filtre spatial
    etree.SubElement(
        bbox_elem, f"{{{ns}}}ValueReference"
    ).text = "geometrie"  # Référence à l'attribut géométrique

    envelope = etree.SubElement(
        bbox_elem,
        "{http://www.opengis.net/gml/3.2}Envelope",
        srsName="urn:ogc:def:crs:EPSG::4326",  # Système de coordonnées pour l'enveloppe
    )

    etree.SubElement(
        envelope, "{http://www.opengis.net/gml/3.2}lowerCorner"
    ).text = f"{ymin_wgs84} {xmin_wgs84}"  # Coin inférieur gauche de l'enveloppe
    etree.SubElement(
        envelope, "{http://www.opengis.net/gml/3.2}upperCorner"
    ).text = f"{ymax_wgs84} {xmax_wgs84}"  # Coin supérieur droit de l'enveloppe

    filtrexml = etree.tostring(
        filtre, encoding="unicode"
    )  # Conversion de l'arbre XML du filtre en chaîne Unicode

    with open(
        f"{PROCESSED_DIR}/filtre_routes_{timestamp}.xml", "w", encoding="utf-8"
    ) as f:  # Ouverture du fichier pour écrire le filtre XML
        f.write(filtrexml)  # Écriture du filtre XML dans le fichier
        print(
            f"Filtre XML écrit dans le fichier {PROCESSED_DIR}/filtre_routes_{timestamp}.xml"
        )  # Message de confirmation

    # Récupération des données depuis le WFS en utilisant le filtre XML généré

    start = 0  # Index de départ pour la pagination des résultats WFS
    params = {
        "SERVICE": "WFS",
        "VERSION": "2.0.0",
        "REQUEST": "GetFeature",
        "TYPENAMES": "BDTOPO_V3:troncon_de_route",
        "OUTPUTFORMAT": "application/json",
        "COUNT": 5000,
        "STARTINDEX": start,
        "FILTER": filtrexml,
    }  # Paramètres pour la requête WFS avec pagination et filtre XML
    results = []  # Liste pour stocker les résultats paginés du WFS

    while True:  # Boucle pour récupérer les données paginées du WFS
        print("Fetching data starting at index:", start, end="\r")
        r = requests.get(
            IGN_WFS_URL, params=params
        )  # Requête HTTP GET vers le WFS avec les paramètres spécifiés
        if (
            r.status_code != 200 or not r.text
        ):  # Vérification du statut de la réponse et de la présence de contenu
            print(r.url)
            print(r.status_code)
            print(r.text[:1000])
            break
        results.append(
            gpd.read_file(BytesIO(r.content))
        )  # Lecture du contenu JSON en GeoDataFrame et ajout à la liste des résultats
        if (
            len(results[-1]) < 5000
        ):  # Si le nombre de résultats récupérés est inférieur à la limite, on a atteint la fin
            break
        start += 5000  # Incrément de l'index de départ pour la prochaine page de résultats WFS
        params["STARTINDEX"] = (
            start  # Mise à jour de l'index de départ pour la prochaine requête WFS
        )

    gdf = pd.concat(
        results, ignore_index=True
    )  # Concaténation de tous les GeoDataFrames paginés en un seul
    print("Total features fetched:", len(gdf))
    print(gdf["importance"].value_counts())

    gdf_route = gdf.to_crs(
        crs
    )  # Transformation du GeoDataFrame dans le système de coordonnées projeté
    stop_animation(stop_event)

    gdf_route[
        [
            "id",
            "nature",
            "importance",
            "nombre_de_voies",
            "largeur_de_chaussee",
            "vitesse_moyenne_vl",
            "sens_de_circulation",
            "geometry",
        ]
    ].to_file(RAW_DIR / "routes.gpkg")
    print("Routes saved to:", RAW_DIR / "routes.gpkg")
    print("-" * 90)
    start_animation(stop_event, message="Initialisation des données de destinations")
    ns = "http://www.opengis.net/fes/2.0"  # Namespace pour le filtre FES 2.0

    filtre = etree.Element(
        f"{{{ns}}}Filter", nsmap={"fes": ns}
    )  # Création de l'élément racine du filtre FES 2.0

    and_elem = etree.SubElement(
        filtre, f"{{{ns}}}And"
    )  # Élément And pour combiner les filtres attributaire et spatial

    # Filtre spatial pour la bbox
    bbox_elem = etree.SubElement(
        and_elem, f"{{{ns}}}BBOX"
    )  # Élément BBOX pour le filtre spatial
    etree.SubElement(
        bbox_elem, f"{{{ns}}}ValueReference"
    ).text = "geometrie"  # Référence à l'attribut géométrique

    envelope = etree.SubElement(
        bbox_elem,
        "{http://www.opengis.net/gml/3.2}Envelope",
        srsName="urn:ogc:def:crs:EPSG::4326",  # Système de coordonnées pour l'enveloppe
    )

    etree.SubElement(
        envelope, "{http://www.opengis.net/gml/3.2}lowerCorner"
    ).text = f"{ymin_wgs84} {xmin_wgs84}"  # Coin inférieur gauche de l'enveloppe
    etree.SubElement(
        envelope, "{http://www.opengis.net/gml/3.2}upperCorner"
    ).text = f"{ymax_wgs84} {xmax_wgs84}"  # Coin supérieur droit de l'enveloppe

    filtrexml = etree.tostring(
        filtre, encoding="unicode"
    )  # Conversion de l'arbre XML du filtre en chaîne Unicode

    with open(
        f"{PROCESSED_DIR}/filtre_za_{timestamp}.xml", "w", encoding="utf-8"
    ) as f:  # Ouverture du fichier pour écrire le filtre XML
        f.write(filtrexml)  # Écriture du filtre XML dans le fichier
        print(
            f"Filtre XML écrit dans le fichier {PROCESSED_DIR}/filtre_za_{timestamp}.xml"
        )  # Message de confirmation

    # Récupération des données depuis le WFS en utilisant le filtre XML généré

    start = 0  # Index de départ pour la pagination des résultats WFS
    params = {
        "SERVICE": "WFS",
        "VERSION": "2.0.0",
        "REQUEST": "GetFeature",
        "TYPENAMES": "BDTOPO_V3:zone_d_activite_ou_d_interet",
        "OUTPUTFORMAT": "application/json",
        "COUNT": 5000,
        "STARTINDEX": start,
        "FILTER": filtrexml,
    }  # Paramètres pour la requête WFS avec pagination et filtre XML
    results = []  # Liste pour stocker les résultats paginés du WFS

    while True:  # Boucle pour récupérer les données paginées du WFS
        print("Fetching data starting at index:", start, end="\r")
        r = requests.get(
            IGN_WFS_URL, params=params
        )  # Requête HTTP GET vers le WFS avec les paramètres spécifiés
        if (
            r.status_code != 200 or not r.text
        ):  # Vérification du statut de la réponse et de la présence de contenu
            print(r.url)
            print(r.status_code)
            print(r.text[:1000])
            break
        results.append(
            gpd.read_file(BytesIO(r.content))
        )  # Lecture du contenu JSON en GeoDataFrame et ajout à la liste des résultats
        if (
            len(results[-1]) < 5000
        ):  # Si le nombre de résultats récupérés est inférieur à la limite, on a atteint la fin
            break
        start += 5000  # Incrément de l'index de départ pour la prochaine page de résultats WFS
        params["STARTINDEX"] = (
            start  # Mise à jour de l'index de départ pour la prochaine requête WFS
        )

    gdf = pd.concat(
        results, ignore_index=True
    )  # Concaténation de tous les GeoDataFrames paginés en un seul
    print("Total features fetched:", len(gdf))
    print("Catégories des zones d'activité ou d'intérêt :")
    print(gdf["categorie"].value_counts())
    gdf_za = gdf.to_crs(
        crs
    )  # Transformation du GeoDataFrame dans le système de coordonnées projeté

    gdf_za["centroid"] = (
        gdf_za.geometry.representative_point()
    )  # Calcul du centroïde de chaque polygone
    gdf_za.set_geometry(
        "centroid", inplace=True
    )  # Définition de la géométrie sur les centroïde
    stop_animation(stop_event)

    gdf_za.drop(columns=["geometry"]).to_file(RAW_DIR / "za.gpkg")
    print(
        f"GeoDataFrame des zones d'activité ou d'intérêt sauvegardé dans {RAW_DIR / 'za.gpkg'}"
    )
    print("-" * 90)
    print("End of processing")

    return (
        pop,
        gdf_route[
            [
                "id",
                "nature",
                "importance",
                "nombre_de_voies",
                "largeur_de_chaussee",
                "vitesse_moyenne_vl",
                "sens_de_circulation",
                "geometry",
            ]
        ],
        gdf_za,
    )


if __name__ == "__main__":
    res = main()
