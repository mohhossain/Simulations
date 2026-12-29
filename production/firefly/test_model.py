import unittest
from model import *
class OscillatorTests(unittest.TestCase):
    def test_phases_metric_range(self):
        p,w=inputs(1)
        for k in [0,COUPLED_K]:
            s,a=simulate(p,w,k)
            self.assertTrue(np.all(s>=0) and np.all(s<TAU))
            self.assertTrue(np.all(a>=0) and np.all(a<=1+1e-12))
    def test_uncoupled_analytic(self):
        p,w=inputs(42);s,a=simulate(p,w,0)
        expected=(p+STEPS*DT*w)%TAU
        np.testing.assert_allclose(np.exp(1j*s[-1]),np.exp(1j*expected),atol=1e-11)
    def test_equal_phase(self):
        p=np.repeat(.7,N);w=np.repeat(TAU,N)
        s,a=simulate(p,w,COUPLED_K)
        np.testing.assert_allclose(a,1,atol=1e-12)
        np.testing.assert_allclose(np.exp(1j*s[-1]),np.exp(1j*(p+STEPS*DT*w)),atol=1e-11)
    def test_global_rotation_invariance(self):
        p,w=inputs(44);s,a=simulate(p,w,COUPLED_K)
        q,b=simulate((p+1.2)%TAU,w,COUPLED_K)
        np.testing.assert_allclose(a,b,atol=1e-11)
        np.testing.assert_allclose(np.exp(1j*(s+1.2)),np.exp(1j*q),atol=1e-10)
    def test_no_leader_symmetric_interaction(self):
        p,w=inputs(502)
        self.assertAlmostEqual(float(np.sum(velocity(p,w,COUPLED_K)-w)),0,places=11)
    def test_seed_reproducible(self):
        self.assertEqual(experiment(SEED,2),experiment(SEED,2))
    def test_result_accounting(self):
        r=experiment(SEED,6)
        self.assertEqual(len(r["results"]),6)
        self.assertEqual(r["increased"]+r["decreased"]+r["ties"],6)
        self.assertAlmostEqual(r["coupled_mean_R"]-r["uncoupled_mean_R"],r["mean_delta_R"])
if __name__=="__main__":unittest.main()
