"""Endpoint restrictions from EViews' Special Equation Expressions (21.6–21.7).

Run: python -m unittest discover -s tests
"""
from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "source_code"))
from common import make_pdl_regressors


class PDLTests(unittest.TestCase):
    def weights(self, k, degree, restriction):
        # An isolated impulse reads off each lag coefficient in chronological order.
        x = pd.Series(np.zeros(2 * k + 3))
        x.iloc[k] = 1
        return make_pdl_regressors(x, k, degree, restriction).iloc[k:2*k+1].to_numpy()

    def test_medicaid_far_endpoint(self):
        w = self.weights(2, 1, "far")[:, 0]
        np.testing.assert_allclose(w / w[0], [1, 2/3, 1/3])
        self.assertAlmostEqual(w[-1] + (w[-1] - w[-2]), 0)

    def test_near_and_both_endpoints(self):
        w = self.weights(2, 1, "near")[:, 0]
        np.testing.assert_allclose(w / w[0], [1, 2, 3])
        w = self.weights(2, 2, "both")[:, 0]
        np.testing.assert_allclose(w / w[0], [1, 4/3, 1])

    def test_constrained_polynomial_space(self):
        # Independent oracle: null space of endpoint evaluation constraints.
        # Compare spaces, since nonsingular reparameterizations are equivalent.
        for k in (3, 6, 12):
            for degree in (2, 3):
                for restriction in (None, "near", "far", "both"):
                    with self.subTest(k=k, degree=degree, restriction=restriction):
                        roots = []
                        if restriction in ("near", "both"):
                            roots.append(-1)
                        if restriction in ("far", "both"):
                            roots.append(k+1)
                        powers = np.arange(degree+1)
                        if roots:
                            c = np.array(roots, dtype=float)[:, None] ** powers
                            _, _, vh = np.linalg.svd(c, full_matrices=True)
                            null = vh[len(roots):].T
                        else:
                            null = np.eye(degree+1)
                        expected = (np.arange(k+1, dtype=float)[:, None] ** powers) @ null
                        actual = self.weights(k, degree, restriction)
                        self.assertEqual(actual.shape, expected.shape)
                        np.testing.assert_allclose(actual @ np.linalg.pinv(actual),
                                                   expected @ np.linalg.pinv(expected), atol=1e-9)

    def test_missing_values_and_index(self):
        x = pd.Series([1., 2., 3., np.nan, 5., 6., 7.], index=pd.period_range("2020Q1", periods=7, freq="Q"))
        result = make_pdl_regressors(x, 2, 1, "far")
        self.assertTrue(result.index.equals(x.index))
        self.assertEqual(result.columns.tolist(), ["pdl_0"])
        self.assertEqual(result.iloc[:, 0].isna().tolist(), [True, True, False, True, True, True, False])

    def test_insufficient_degree(self):
        for degree, restriction in ((0, "near"), (0, "far"), (0, "both"), (1, "both")):
            with self.assertRaises(ValueError):
                make_pdl_regressors(pd.Series([1., 2., 3.]), 2, degree, restriction)


if __name__ == "__main__":
    unittest.main()
