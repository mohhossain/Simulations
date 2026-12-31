import unittest
from model import *
class TrafficTests(unittest.TestCase):
    def test_reproducible(self):
        self.assertEqual(case(7),case(7))
        self.assertEqual(experiment(8),experiment(8))
    def test_conservation(self):
        for h in [case(22),case(22,True)]:
            for ps,vs in h:
                self.assertEqual(len(set(ps)),CARS)
                self.assertTrue(all(0<=p<CELLS for p in ps))
                self.assertTrue(all(0<=v<=VMAX for v in vs))
    def test_pair(self):
        a,b=case(42),case(42,True)
        self.assertEqual(a[:10],b[:10])
        self.assertTrue(all(b[t][1][0]==0 for t in range(10,13)))
    def test_metric(self):
        self.assertEqual(slow_seconds([([0,1,2],[0,1,2])]),2)
if __name__=="__main__":unittest.main()
