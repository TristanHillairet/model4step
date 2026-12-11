# model4step v0.1.0

Implémentation d'un modèle 4 étapes de transport jouet.

Le fonctionnement du modèle 4 étape est le suivant :
- étape 1 : Génération des déplacements à simuler
- étape 2 : Distribution des destinations de chaque déplacements
- étape 3 : Détermination du choix modal de déplacement (voiture / transports en communs / etc...)
- étape 4 : Affectation d'un trajet à pour chaque déplacement puis mesure des performances du réseau. 

Additionnellement, une étape 0 d'initialisation des données conforme au norme des inputs du modèle est proposée.

## Sommaire

[Installation](#installation)
[Exécution](#exécution)
[Structure](#structure)
[Données](#données)
    1. [Inputs](#inputs)
    2. [Outputs](#outputs)
[Description](#description)
    1. [Génération](#génération)
    2. [Distribution](#distribution)
    3. [Choix modal](#choix)
    4. [Affectation](#affectation)


## Installation

L'installation et l'exécution de ce package a été réalisée pour des utilisateurs munis d'une version de python 3.12.3 . Une foix l'archive téléchargée et décompressée, il faut exécuter les commandes suivantes à la racine du dossier model4step.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Avant de lancer le modèle, il est nécéssaire d'initialiser les dossiers de données.

```bash
chmod u+x builder.sh
bash builder.sh
```

Pour installer les données INSEE nécéssaire à l'initialisation de données avec le script `_init_data.py` il faut lancer la commande

```bash
bash builder.sh --insee
```

## Exécution

Pour lancer le modèle différent moyens sont proposés.

L'exécution principale lance une simulation complète en prenant en input les données du dossier `data/raw/`. S'il n'y a pas de données valides dans `data/raw/` il est proposé d'initialiser un jeu de données à partir d'un fichier .geojson.
```bash
python -m model4step
```

L'exécution prend en configuration d'entrée le fichier `conf.yaml` à la racine du dossier model4step
```bash
cat conf.yaml
```

Il est également possible de lancer l'exécution du modèle étape par étape avec l'enchaînement de commandes suivants.
```bash
python -m model4step._generation
python -m model4step._distribution
python -m model4step._choix_modal
python -m model4step._affectation
```

Plus de détails sur chaque commande sont donnés plus bas.

Le dossier `notebooks/` contient également l'ensemble des 4 étapes détaillées dans 4 notebooks exécutables par blocs. 

## Structure

- `src/model4step/` : code source
- `data/raw/` : données brutes (inputs)
- `data/processed/` : données traitées (déplacements)
- `outputs/` : résultats
- `tests/` : tests unitaires et explorations OpenMole
- `notebooks/` : notebooks Jupyter

## Données

L'objectif du modèle est de transformer une ensemble de 3 jeux de données géographique sur la population en ponctuels (demande), les zones d'activités ponctuels (offre) et un réseau de transports linéaire (routes) en  3 autres jeux représentant, la congestion et utilisation dur réseau, l'accessibilité de zones d'activités, la facilité de déplacement de la population.

### 1. Inputs

Le modèle prend en entrée 3 jeux de données qui doivent être renseigné dans le dossier `data/raw/` :
- Un fichier de population `pop.gpkg` qui représente la répartition spatiale de la population dans  la zone d'étude sous forme de points(x,y). Ce fichier doit contenir les informations suivantes :
  - `idcar` L'identifiant du foyer de population
  - `ind`  Le nombre d'individu résidents dans le foyer.

![Exemple de fichier pop.gpkg](./img/pop.png)

- Un fichier des offre de déplacements `za.gpkg` qui représente la réparitition spatiale des zones d'activités ou d'intérêts dans la zone sous forme de points(x,y). Ce fichier doit contenir les informations suivantes :
  - `categorie` La catégorie d'activité ou d'intérêt de la zone (i.e. Culture et loisirs).
  - `importance` Le niveau d'importance de la zone d'activité (attractivité).

![Exemple de fichier za.gpkg](./img/za.png)
 
- Un fichier de réseau de transport sous forme de linestring(x, y, z). Ce fichier doit contenir les informations suivantes :
  - `importance`importance du tronçon (1 le plus important)
  - `nombre_de_voies` Le nombre d'usage en parallèle sur le tronçon
  - `vitesse_moyenne_vl` La vitesse moyenne de déplacement d'un individu le long du tronçon en km/h.
  - `sens_de_circulation` Le sens de circulation le long du tronçon (Sens direct, Sens inverse ou Double sens)

![Exemple de fichier de réseau de tranport](./img/routes.png)

Une alternative pour initialiser les données inputs du modèle est de renseigner un fichier .geojson en France métropolitaine (EPSG:2154) ou en Outre-mer français (EPSG:2975 ou EPSG:5490) dans la commande suivante en amont de la simulation

```bash
python -m model4step._init_data \
    -in chemin/vers/fichier.geojson \
    -res 1km \
    -imp 4
```  

Ce script récupère les données de population carroyées de l'INSEE (stockées dans `data/raw/`) puis les aggrège à la résolution `-res` voulue (1km ou 200m). Puis il utilise les [services WFS Géoplateforme](https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/diffusion/wfs/) pour récupérer les objets de la [BD TOPO IGN](https://cartes.gouv.fr/rechercher-une-donnee/dataset/IGNF_BD-TOPO) des dimensions Tronçons de routes d'importance définie (ici 4 et moins) et Zones d'activité et d'intérêts.

### 2. Outputs

Les données en sortie de la simulation sont stockées dans le dossier `outputs/`
Les outputs de la simulation sont les datasets suivants :
- congestion.gpkg, le réseau de transport initial avec la congestion (usages/voies) de chaque tronçons.

![Exemple de la congestion en output](./img/congestion.png)

- Graph.gml la modélisation en graphe mathématique du réseau de transports
- pop_error_calc.gpkg Population devant se déplacer pour laquelle aucun chemin n'a été trouvé dans le graphe.
- pop_output.gpkg Répartition spatiale de la population de déplaçant et coût moyen de déplacement par cellules.

![Coût de déplacement par cellule de populations en sortie](./img/cout.png)

- za_error_calc.gpkg Destination non atteinte lors du calcul de chemin.
- za_output.gpkg Répartition spatiable des destination et leur niveau d'accessibilité.

![Exemple de l'accessiblité des destinations en sortie](./img/acces.png)

## Description

Certaines étapes du modèle impliquant des fonctions probabilistes, il s'agit d'un modèle stochastique. Pour rendre chaque simulation réplicable, le paramètre de configuration `seed` peut être fixé dans le fichier de configuration.

### 1. Génération
La première étape du modèle doit répondre à la question : qui se déplace ?

Le script prend en entrée les données carroyées de population `pop.gpkg` et établi pour chaque individu s'il se déplace ou non en fonction du paramètre `p_dep`. Si ce parmètre est à 0, aucun individu ne se déplace s'il est à 1, tout les individus se déplacent.

En sortie, le script génère un fichier `data/processed/deplacements.gpkg` rencensant le point de départ de chaque déplacements à simuler.

### 2. Distribution
La deuxième étape répond à la question : Vers où les individus se déplaçant se dirigent-ils ?

Le script récupère en entrée les déplacements de la 1ère étape ainsi que les destination renseignées dans `za.gpkg`  et attribue à chaque déplacement une destination aléatoires parmis les `NLook` destinations considérées  (à fixer dans la configuration). Pour déterminer les destination candidates, chaque déplacement tire aléatoirement une catégorie cible selon les catégories des destinations avec une distribution de probabilité definie dans la configuration par le dictionnaire  `categorie_values` ²(si None la distribution est uniforme pas défaut).

La probabilité d'affectation d'une destination canditate est définie selon la normalisation entre les candidats de la fonction suivante :  
$$
poid(dest) = \frac{k_{importance} * importance(dest)}{k_{distance} * distance(dest)^2}
$$
où $k_{importance}$ et $k_{distance}$ sont les  pondération de l'importance de la destination et du carré de la distance de la destination par rapport au point de départ. Ces poids sont définit par les valeurs `k_importance` et `k_distance` de la configuration.

En sortie, le script mets à jour le fichier `data/processed/deplacements.gpkg` en y ajoutant les informations sur la destination pour chaque déplacement.

### 3. Choix modal
La troisième étape répond à la question : par quel moyens les individus se déplacent-ils ?

Le script reprend en entrée le fichier `data/processed/deplacements.gpkg`

Dans ce modèle, il s'agit d'un choix binaire : soit le déplacement d'effectue dans le réseau renseigné  soit le déplacement s'effectue en dehors.

Pour chaque déplacement, on définit la probabilité d'utilisation du réseau renseigné selon la distribution suivante :
$$
p_{reseau}(distance) = \max(0, \min(1, 0.5 + pente * \ln(\frac{distance}{P_{50}})))
$$
Où $P_{50}$ représente la distance (en mètres) à laquelle la probabilité qu'un indivisu se déplace sur les réseau routier est de 50% definitpar le paramètre `seuil` de la configuration et $pente$ détermine la pondération du logarithme de la distance.

En sortie, le script mets à jour le fichier `data/processed/deplacements.gpkg` en ne gardant que les déplacements dont le choix modal est dans le réseau renseigné.

### 4. Affectation
La dernière étape répodn à la question : par quel trajet les déplacements s'effectuent-ils ?

Le script prend en entrée, le fichier des déplacement dans le réseau issu de l'étape 3 `data/processed/deplacements.gpkg` ainsi que le fichier de réseau `routes.gpkg`

La première étape constitue à créer un graphe mathématique orienté et multi-arête (MultiDiGraph) à partir des tronçons de `routes.gpkg`. Le poid des arcs du graphe est calculé en utilisant la fonction suivante :
$$
poid(arc) = 3.6 * \frac{longueur(arc)}{vitesse_{moyenne}(arc)}
$$
Cette fonction représente une estimation pour chaque arc, le temps de parcours nécéssaire pour le traverser en secondes.

Ensuite pour chaque déplacement, on détermine le plus court chemin en utilisant [l'algorithme de Dijkstra](https://fr.wikipedia.org/wiki/Algorithme_de_Dijkstra) entre le point de départ et le point d'arrivée (en utilisant les poids calculés). Enfin à partir des chemins calculés, on calcul pour chaque tronçons son utilisation totales et sa congestion selon la fonction ci-dessous :
$$
congestion(arc) = \frac{N_{utilisation}(arc)}{N_{voies}(arc)}
$$

En sortie , le script écrit les fichier suivants :
- `outputs/congestion.gpkg` le réseau en entrée en y rajoutant la congestion estimée par arc ainsi que les composantes connexes (fortes et faibles) pour chaque tronçons.
- `outputs/Graph.gml` le graphe mathématique calculé à partir du réseau en entrée.
- `outputs/pop_output.gpkg` la répartition spatiale de la population se déplaçant  avec le coût moyen de déplacement par foyers.
- `outputs/za_output.gpkg` la répartition spatiale des destinations avec le nombre d'individus se rendant à la destination, le coût moyen et la distance parcourue pour s'y rendre.
- également deux fichiers du type `outputs/*_error_calc.gpkg` qui représente les origines et destinations pour lesquels aucun chemin valide n'a été trouvé en utilisant le graphe calculé.


## Informations

S'agissant d'un modèle 'jouet' les fonctions de distribution on été choisie arbitrairement en utilisant des idées naïvement logique.

L'IA Copilot a été utilisée pour commenter le code et structurer certains blocs. 

Les prochaines améliorations envisagées sont :
- intégrer une génération de datasets  aléatoire dans une grille pour permttre d'augmenter le nombre de simulation réalisable en un temps réduit.
- intégrer la possibilité d'ajouter des choix modaux supplémentaires via d'autres fichiers linestring(x, y, z).
