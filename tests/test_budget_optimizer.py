import unittest
import numpy as np
import pandas as pd
from backend import budget_optimizer as b


class Budget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=b.history()
        cls.t,_=b.prepare(cls.d,cls.d.day_.min(),cls.d.day_.max())

    def test_all_objectives(self):
        original=self.t.copy(deep=True)
        for objective in b.OBJECTIVES:
            for risk,limit in b.RISKS.items():
                r=b.allocate(self.t,risk=risk,objective=objective,minimum=1)
                self.assertAlmostEqual(r.recommended.sum(),self.t.spend.sum(),places=2)
                self.assertTrue(r.recommended.between(r.floor,r.cap).all())
                self.assertTrue((r.recommended>=1).all())
                self.assertTrue((r.recommended<=r.capacity+.001).all())
                self.assertTrue((r.recommended<=r.recommended.sum()*.1).all())
                self.assertTrue((r.change.abs()<=r.spend*limit+.0001).all())
        pd.testing.assert_frame_equal(original,self.t)

    def test_filters_and_missing(self):
        d=self.d.copy()
        d.loc[d.index[:20],"spend"]=np.nan
        t,w=b.prepare(d,d.day_.min(),d.day_.max(),["Delhi"])
        self.assertEqual(set(t.city),{"Delhi"})
        self.assertTrue(t.clicks.ge(100).all())
        self.assertTrue(t.days.ge(14).all())
        self.assertFalse(t.spend.isna().any())
        small,_=b.prepare(d,d.day_.max()-pd.Timedelta(days=3),d.day_.max())
        self.assertTrue(small.empty)

    def test_bad_limits(self):
        for settings in [dict(budget=10),dict(minimum=1e8),dict(concentration=.00001),dict(budget=np.nan)]:
            with self.assertRaises(ValueError):
                b.allocate(self.t,**settings)

    def test_stability(self):
        stats=b.backtest(self.d)
        self.assertGreater(stats["matched"],0)
        self.assertLessEqual(abs(stats["rank_correlation"]),1)

