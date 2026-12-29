import unittest
import math
import numpy as np
from simulations.monte_carlo_pi import model as pi
from simulations.pendulum import model as pendulum
from simulations.three_body import model as gravity

class Models(unittest.TestCase):
    def test_pi(self):
        p,i,c=pi.run(100000,123)
        self.assertEqual(int(c[-1]),int(i.sum()))
        self.assertLess(abs(4*c[-1]/len(p)-math.pi),.03)
        np.testing.assert_array_equal(p,pi.run(100000,123)[0])
    def test_pendulum(self):
        y=list(pendulum.simulate(10,10))[-1]
        p,q=pendulum.endpoints(y)
        self.assertTrue(np.isfinite(y).all())
        np.testing.assert_allclose(np.linalg.norm(p,axis=1),1)
        np.testing.assert_allclose(np.linalg.norm(q-p,axis=1),1)
    def test_gravity_energy_and_momentum(self):
        p,v=gravity.initial(); e0=gravity.energy(p,v)
        for p,v in gravity.simulate(300):
            self.assertLess(abs((gravity.energy(p,v)-e0)/e0),.001)
        np.testing.assert_allclose(v.sum(axis=0),0,atol=1e-10)

if __name__=="__main__": unittest.main()
