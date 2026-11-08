"""Regression against recorded pyBISAR 2.0.2 multi-geometry results."""

import json

import numpy as np
import pytest

from examples.bisar_extended import MODELS, REFERENCE, openpave_result


REFERENCES = json.loads(REFERENCE.read_text(encoding="utf-8"))
CASES = [(name, i) for name, model in MODELS.items()
         for i in range(len(model["compliances"]))]


@pytest.mark.parametrize("name,index", CASES, ids=lambda value: str(value))
def test_extended_bisar_reference(name, index):
    model = MODELS[name]
    assert len(REFERENCES[name]) == len(model["compliances"])
    reference = REFERENCES[name][index]
    actual = openpave_result(model, model["compliances"][index])
    # Relative error is useful for nonzero deflections; absolute bounds avoid
    # unstable relative comparisons for near-zero shear and horizontal motion.
    for field in actual:
        assert len(reference[field]) == len(model["points"])
        assert np.all(np.isfinite(actual[field]))
    np.testing.assert_allclose(actual["dz"], reference["dz"], rtol=0.0015, atol=1e-6)
    np.testing.assert_allclose(actual["dx"], reference["dx"], rtol=0, atol=5e-5)
    np.testing.assert_allclose(actual["szz"], reference["szz"], rtol=0, atol=1e-5)
    np.testing.assert_allclose(actual["stress_xz"], reference["stress_xz"], rtol=0, atol=4e-6)
