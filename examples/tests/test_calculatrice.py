"""Tests du module d'exemple."""

from calculatrice import additionner


def test_additionner_deux_nombres_positifs():
    assert additionner(2, 3) == 5


def test_additionner_avec_un_nombre_negatif():
    assert additionner(5, -7) == -2
