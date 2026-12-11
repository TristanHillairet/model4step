# ./.venv/bin/python
#
# Date  : 2026-12-09
# Author: THillairet
#
# ------------------------------------------------------
# Dépendances
# ------------------------------------------------------
import pytest  # Bibliothèque pour les tests unitaires

import model4step.fonctions as f  # Importation du module contenant les fonctions à tester


# ---------------------------------------------------
# clean_processed_dir
# ---------------------------------------------------
def test_clean_processed_dir(tmp_path, monkeypatch):
    """Vérifie que tous les fichiers et dossiers sont supprimés."""

    # Préparation d'un répertoire temporaire
    (tmp_path / "file.txt").write_text("test")

    subdir = tmp_path / "subdir"
    subdir.mkdir()
    (subdir / "nested.txt").write_text("test")

    # Remplacement du répertoire de traitement
    monkeypatch.setattr(f, "PROCESSED_DIR", tmp_path)

    f.clean_processed_dir()

    assert list(tmp_path.iterdir()) == []


def test_clean_processed_dir_empty(tmp_path, monkeypatch):
    """Vérifie le comportement sur un répertoire vide."""

    monkeypatch.setattr(f, "PROCESSED_DIR", tmp_path)

    f.clean_processed_dir()

    assert list(tmp_path.iterdir()) == []


# ---------------------------------------------------
# distribution_modale
# ---------------------------------------------------
def test_distribution_modale_reference():
    """La probabilité vaut 0.5 lorsque x = x0."""

    assert f.distribution_modale(10, 10, 0.2) == pytest.approx(0.5)


def test_distribution_modale_increasing():
    """Vérifie l'évolution de la probabilité pour k positif."""

    y1 = f.distribution_modale(5, 10, 0.2)
    y2 = f.distribution_modale(10, 10, 0.2)
    y3 = f.distribution_modale(15, 10, 0.2)

    assert y1 < y2 < y3


def test_distribution_modale_decreasing():
    """Vérifie l'évolution de la probabilité pour k négatif."""

    y1 = f.distribution_modale(5, 10, -0.2)
    y2 = f.distribution_modale(10, 10, -0.2)
    y3 = f.distribution_modale(15, 10, -0.2)

    assert y1 > y2 > y3


@pytest.mark.parametrize(
    "x, x0, k",
    [
        (0.01, 10, 0.5),
        (1000, 10, 0.5),
        (10, 10, 10),
        (10, 10, -10),
    ],
)
def test_distribution_modale_bounds(x, x0, k):
    """La probabilité doit toujours être comprise entre 0 et 1."""

    result = f.distribution_modale(x, x0, k)

    assert 0 <= result <= 1


# ---------------------------------------------------
# snap_to_grid
# ---------------------------------------------------
def test_snap_to_grid_default():
    """Vérifie l'alignement sur une grille de taille 1."""

    result = f.snap_to_grid((1.8, 2.9))

    assert result == (1, 2)


def test_snap_to_grid_custom_size():
    """Vérifie l'alignement sur une grille personnalisée."""

    result = f.snap_to_grid((5.8, 9.2), grid_size=2)

    assert result == (4, 8)


def test_snap_to_grid_negative_coordinates():
    """Vérifie le comportement avec des coordonnées négatives."""

    result = f.snap_to_grid((-1.5, -2.5))

    assert result == (-2, -3)


def test_snap_to_grid_already_aligned():
    """Vérifie les coordonnées déjà alignées."""

    result = f.snap_to_grid((2, 5), grid_size=1)

    assert result == (2, 5)


# ------------------------------------------------EOF
