import unittest
import numpy as np
from studio import models

class RandomizedModels(unittest.TestCase):
    def test_checkout_replays_and_compares_same_customers(self):
        a=models.checkout(123); b=models.checkout(123); c=models.checkout(124)
        np.testing.assert_array_equal(a['arrivals'],b['arrivals'])
        self.assertFalse(np.array_equal(a['arrivals'],c['arrivals']))
        self.assertTrue(np.all(a['shared']>=a['arrivals']))
        self.assertTrue(np.all(a['separate']>=a['arrivals']))
        for policy in ('shared','separate'):
            for k in range(3):
                ids=np.flatnonzero(a[policy+'_servers']==k)
                self.assertTrue(np.all(a[policy][ids[1:]]>=a[policy][ids[:-1]]+a['service'][ids[:-1]]))
    def test_birthdays_replays_and_counts(self):
        a=models.birthdays(123); b=models.birthdays(123)
        np.testing.assert_array_equal(a['groups'],b['groups'])
        self.assertAlmostEqual(a['collisions'].mean(),.507,delta=.06)
    def test_pi_replays(self):
        a=models.pi_points(7,100000);b=models.pi_points(7,100000)
        np.testing.assert_array_equal(a['points'],b['points'])
        self.assertAlmostEqual(4*a['inside'].mean(),np.pi,delta=.03)
