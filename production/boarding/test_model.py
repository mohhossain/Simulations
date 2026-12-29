import unittest
from model import *
class BoardingTests(unittest.TestCase):
    def test_seed_reproducibility(self):
        self.assertEqual(experiment(SEED,3),experiment(SEED,3))
    def test_pairing_and_block_order(self):
        stow,penalty,a,b=attributes(10)
        self.assertEqual(len(stow),N);self.assertEqual(len(penalty),N)
        self.assertTrue(all(3<=x<=10 for x in stow))
        self.assertTrue(all(2<=x<=4 for x in penalty))
        self.assertEqual(sorted(a),sorted(b))
        self.assertEqual([row(x)//4 for x in b],sorted([row(x)//4 for x in a],reverse=True))
        for block in range(3):self.assertEqual([x for x in a if row(x)//4==block],[x for x in b if row(x)//4==block])
    def test_seating_conflict(self):
        self.assertEqual(duration(0,[4]*N,[3]*N,{1}),7)
        self.assertEqual(duration(0,[4]*N,[3]*N,{2}),4)
        self.assertEqual(duration(3,[4]*N,[3]*N,{2}),7)
    def test_trace_integrity(self):
        stow,penalty,a,b=attributes(99)
        for order in (a,b):
            t,trace=run(order,stow,penalty,True)
            self.assertEqual(len(trace),t+1)
            self.assertEqual(len(trace[0]["queue"]),N)
            self.assertEqual(trace[-1]["seated"],list(range(N)))
            for step,(prev,current) in enumerate(zip(trace,trace[1:])):
                old={p:i for i,p in enumerate(prev["aisle"]) if p is not None}
                new={p:i for i,p in enumerate(current["aisle"]) if p is not None}
                self.assertEqual(len(new)+len(current["seated"])+len(current["queue"]),N)
                self.assertEqual(len(set(new)|set(current["seated"])|set(current["queue"])),N)
                for p,newrow in new.items():
                    self.assertTrue(newrow<=row(p))
                    if p in old:
                        self.assertIn(newrow-old[p],(0,1))
                        if newrow!=old[p]:self.assertIsNone(prev["aisle"][newrow])
                    else:self.assertEqual(newrow,0)
                for p in set(current["seated"])-set(prev["seated"]):self.assertEqual(old[p],row(p))
    def test_same_trace_same_result(self):
        s,p,a,_=attributes(10)
        self.assertEqual(run(a,s,p,True),run(a,s,p,True))
    def test_invalid_passengers(self):
        with self.assertRaises(ValueError):run([0]*N,[3]*N,[2]*N)
    def test_complete_experiment(self):
        r=experiment(SEED)
        self.assertEqual(len(r["results"]),TRIALS)
        self.assertEqual(r["back_faster"]+r["random_faster"]+r["ties"],TRIALS)
        self.assertAlmostEqual(r["back_mean"]-r["random_mean"],r["mean_back_minus_random"])
if __name__=="__main__": unittest.main()
