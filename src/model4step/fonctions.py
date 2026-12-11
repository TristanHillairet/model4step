# ./.venv/bin/python
#
# Date  : 2026-12-09
# Author: THillairet
#
# ------------------------------------------------------
# Dépendances
# ------------------------------------------------------
import itertools  # Bibliothèque pour les itérateurs, utilisée notamment pour la boucle cyclique dans l'animation du traitement en cours
import threading  # Bibliothèque pour la gestion des threads, utilisée pour l'animation du traitement en cours
import time  # Bibliothèque pour la gestion du temps, utilisée notamment pour mesurer la durée de l'animation du traitement en cours

import numpy as np  # Bibliothèque pour les calculs numériques, utilisée notamment pour la fonction log et clip

from model4step.utils import *  # Importation des utilitaires définis dans le module utils.py


# ------------------------------------------------------
# Fonctions utilitaires
# ------------------------------------------------------
def clean_processed_dir():
    """
    Nettoie le répertoire de traitement en supprimant tous les fichiers et dossiers qu'il contient.
    """
    for f in PROCESSED_DIR.glob(
        "*"
    ):  # Parcourt tous les fichiers et dossiers du répertoire de traitement
        if f.is_file():  # Supprime le fichier s'il s'agit d'un fichier
            print(f"Deleting file: {f}")  # Affiche le fichier en cours de suppression
            f.unlink()
        elif f.is_dir():  # Supprime le dossier s'il s'agit d'un dossier
            import shutil

            print(
                f"Deleting directory: {f}"
            )  # Affiche le dossier en cours de suppression
            shutil.rmtree(f)


def start_animation(stop_event, message="Traitement en cours"):
    global thread

    stop_event.clear()

    def animate():
        start_time = time.perf_counter()
        for char in itertools.cycle("|/-\\"):
            if stop_event.is_set():
                break

            elapsed_time = time.perf_counter() - start_time
            print(f"\r{message} {char} [{elapsed_time:.1f}s]", end="", flush=True)
            time.sleep(0.1)

        # Efface la ligne
        print("\r" + " " * 60 + "\r", end="", flush=True)

    thread = threading.Thread(target=animate, daemon=True)
    thread.start()


def stop_animation(stop_event):
    stop_event.set()

    if thread is not None:
        thread.join()


def distribution_modale(x, x0, k):
    """
    Calcule la probabilité du choix modal selon une distribution logarithmique.

    Parameters:
    x : float
        Distance ou variable d'intérêt.
    x0 : float
        Seuil où la probabilité est de 0.5.
    k : float
        Pente de la distribution (influence la rapidité du changement de probabilité avec la distance).

    Returns:
    float
        Probabilité du choix modal, limitée entre 0 et 1.
    """
    y = 0.5 + k * np.log(
        x / x0
    )  # Calcul de la probabilité selon la distribution logarithmique
    return np.clip(y, 0, 1)  # Limite la probabilité entre 0 et 1


def snap_to_grid(coord, grid_size=1):
    """
    Ajuste les coordonnées pour les aligner sur une grille.

    Parameters:
    coord : tuple
        Coordonnées (x, y) à ajuster.
    grid_size : int, optional
        Taille de la grille (par défaut 1).

    Returns:
    tuple
        Coordonnées ajustées sur la grille.
    """
    return tuple((c // grid_size) * grid_size for c in coord)


# ---------------------------------------------------EOF
