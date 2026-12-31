"""<venv python> vehicles/kc135r/tests/test_model.py      (numpy and Pillow only, no Blender)"""
import json
import os
import sys
import unittest
import numpy as np
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, REPO)
from kc135 import airframe as A, refuel, rig, spec as S  # noqa: E402
from kc135.meshlib import to_model  # noqa: E402

PARTS = {p.name: p for p in A.build(0)}


def pts(*prefix, skip=()):
    return np.vstack([p.v for n, p in PARTS.items() if n.startswith(prefix or ('',)) and not n.startswith(tuple(skip) or ('~',))])


class Dimensions(unittest.TestCase):
    def test_length_span_height(self):
        v = pts(skip=('boom_', 'ruddevator'))
        self.assertAlmostEqual(np.ptp(v[:, 0]), S.LENGTH, delta=0.05)
        self.assertAlmostEqual(np.ptp(v[:, 1]), S.SPAN, delta=0.02)
        self.assertAlmostEqual(v[:, 2].max() - v[:, 2].min(), S.HEIGHT, delta=0.05)

    def test_nasa_planform(self):
        """Leading-edge sweeps in the NASA table follow from chord and quarter-chord data."""
        for surf, le in ((A.WING, 37.55), (A.STAB, 39.35), (A.FIN, 36.15)):
            a, b = surf.semi * 0.4, surf.semi * 0.95
            got = np.degrees(np.arctan((surf.edges(b)[0] - surf.edges(a)[0]) / (b - a)))
            self.assertAlmostEqual(got, le, delta=0.6)

    def test_fuselage_section(self):
        p = A.fus_point(18.0, np.linspace(0, 2 * np.pi, 721))
        self.assertAlmostEqual(np.ptp(p[:, 1]), 144 * 0.0254, delta=0.02)
        self.assertAlmostEqual(np.ptp(p[:, 2]), 166 * 0.0254, delta=0.02)

    def test_engine_positions(self):
        for n, (bl, _, _) in S.ENGINES.items():
            self.assertAlmostEqual(np.mean([q[1] for q in PARTS[f'cowl_{n}'].v[:-1]]), bl, delta=0.05)


class Mesh(unittest.TestCase):
    def test_symmetry(self):
        for n in PARTS:
            if n.endswith('_l') and n[:-2] + '_r' in PARTS and n != 'nav_l':
                a, b = np.array(PARTS[n].v), np.array(PARTS[n[:-2] + '_r'].v)
                b = b * [1, -1, 1]
                self.assertTrue(np.allclose(a.min(0), b.min(0), atol=0.02) and np.allclose(a.max(0), b.max(0), atol=0.02), n)

    def test_budget_and_uvs(self):
        self.assertLess(sum(p.tris() for p in PARTS.values()), 75000)
        for p in PARTS.values():
            uv = np.array([u for f in p.uv for u in f])
            self.assertTrue(np.isfinite(uv).all() and uv.min() > -0.001 and uv.max() < 1.001, p.name)

    def test_shells_face_outward(self):
        """Signed volume is positive once the axes are converted and winding reversed."""
        for n in ('fuselage', 'fin', 'boom_sheath', 'pylon_1', 'cowl_1', 'wing_l', 'wing_r',
                  'boom_pod', 'ruddevator_l', 'ruddevator_r'):
            v, f = PARTS[n].welded()
            v = to_model(v)
            v = v - v.mean(0)
            vol = sum(np.dot(v[g[0]], np.cross(v[g[i + 1]], v[g[i]])) / 6 for g in f for i in range(1, len(g) - 1))
            self.assertGreater(vol, 0, n)


class Boom(unittest.TestCase):
    def test_forward_and_inverse_agree_with_rig(self):
        for el in (-11, 20, 30, 40, 50):
            for az in (-15, 0, 10):
                for ft in (0, 6.1, 12.2, 18.3):
                    want = rig.ue(rig.nozzle_at(el, az, ft))
                    got = refuel.nozzle(el, az, ft * S.FT * 100)
                    self.assertTrue(np.allclose(want, got, atol=0.1))
                    self.assertTrue(np.allclose(refuel.solve(got), (el, az, ft * S.FT * 100), atol=0.02))

    def test_signs(self):
        x, y, z = refuel.nozzle(30, 10, 300)
        self.assertLess(x, refuel.PIVOT[0])         # aft
        self.assertLess(z, refuel.PIVOT[2])         # down
        self.assertLess(y, 0)                       # positive azimuth = aircraft left

    def test_ideal_contact_is_in_the_f16_envelope(self):
        c = refuel._B['ideal']
        self.assertTrue(refuel.in_envelope(c['elevation'], c['azimuth'], c['extension']))
        self.assertFalse(refuel.in_envelope(22, 0, c['extension']))         # F-16 limit is 25 deg
        self.assertTrue(refuel.in_envelope(22, 0, c['extension'], f16=False))
        p = rig.tanker_data()['attach_points']['att_contact']['location']
        self.assertTrue(np.allclose(p, refuel.nozzle(c['elevation'], c['azimuth'], c['extension']), atol=0.1))

    def test_director_lights(self):
        c = refuel._B['ideal']
        self.assertEqual(refuel.director_lights(c['elevation'], c['extension']), ('M_PDL_ELEV_CENTRE', 'M_PDL_TELE_CENTRE'))
        self.assertEqual(refuel.director_lights(45, 600), ('M_PDL_ELEV_U', 'M_PDL_TELE_F'))
        self.assertEqual(refuel.director_lights(26, 250), ('M_PDL_ELEV_DN_GRN', 'M_PDL_TELE_AFT_RED'))
        slots = {p.mat for p in PARTS.values()}
        for el in np.linspace(10, 50, 60):
            for ext in np.linspace(0, 563, 40):
                self.assertTrue(set(refuel.director_lights(el, ext)) <= slots)

    def test_exported_json_is_current(self):
        path = os.path.join(REPO, 'export', 'kc135_tanker_data.json')
        if os.path.exists(path):
            with open(path) as f:
                self.assertEqual(json.load(f), json.loads(json.dumps(rig.tanker_data())))


if __name__ == '__main__':
    unittest.main()
