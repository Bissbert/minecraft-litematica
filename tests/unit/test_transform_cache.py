"""Tests for Transform inverse caching and is_identity."""

import numpy as np

from litematica.core.transform import Transform


def test_identity_recognised():
    assert Transform.identity().is_identity()


def test_translation_is_not_identity():
    assert not Transform.translation(1, 0, 0).is_identity()


def test_inverse_matrix_cached():
    t = Transform.translation(3, 4, 5)
    expected = np.linalg.inv(t.matrix)
    assert np.allclose(t._inverse_matrix, expected)


def test_apply_inverse_round_trip():
    t = (
        Transform.translation(2, -1, 4)
        .then(Transform.rotation_y(30))
        .then(Transform.scale(2.0))
    )
    p = (1.0, 2.0, 3.0)
    forward = t.apply(p)
    back = t.apply_inverse(forward)
    assert all(abs(b - a) < 1e-9 for a, b in zip(p, back))


def test_to_dict_decomposes_pure_translation():
    t = Transform.translation(1, 2, 3)
    d = t.to_dict()
    assert d == {"translate": [1.0, 2.0, 3.0]}


def test_to_dict_identity_is_empty():
    assert Transform.identity().to_dict() == {}


def test_to_dict_general_matrix_round_trips():
    t = Transform.rotation_z(45)
    d = t.to_dict()
    assert "matrix" in d
    restored = Transform.from_dict(d)
    assert np.allclose(restored.matrix, t.matrix)
