import itertools, unittest
from parl.lab import *
class Tests(unittest.TestCase):
    def test_schedule_invalid(self):
        with self.assertRaises(ValueError): check_schedule([2,3],2,[[0],[0]])
    def test_exact_against_bruteforce(self):
        for jobs in ([1,2,3],[4,4,7,2],[9,3,5,8,1]):
            for m in (2,3):
                brute=min(max(sum(j for j,b in zip(jobs,a) if b==i) for i in range(m)) for a in itertools.product(range(m),repeat=len(jobs)))
                self.assertEqual(exact_opt(jobs,m),brute)
    def test_chain(self):
        self.assertEqual(check_chain(15,shortest_chain(15)),5)
        with self.assertRaises(ValueError): check_chain(7,[1,2,7])
    def test_known_chain(self):
        self.assertEqual(check_chain(1,shortest_chain(1)),0)
        self.assertEqual(check_chain(16,shortest_chain(16)),4)
    def test_bench(self):
        r=run(698)
        for k in ('scheduling','addition_chains'): self.assertLessEqual(r[k]['candidate_sum'],r[k]['baseline_sum'])
        self.assertEqual(r['scheduling']['instances'],40)
if __name__=='__main__': unittest.main()
