import unittest
import numpy as np
import pandas as pd
from backend import forecasting as f


class Forecast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=f.series(f.panel())

    def test_range_dates(self):
        for h in f.HORIZONS:
            for key in f.METRICS:
                r,m=f.forecast(self.t,key,h)
                self.assertEqual(r.date.min(),self.t.index[-1]+pd.Timedelta(days=1))
                self.assertEqual(r.date.max(),self.t.index[-1]+pd.Timedelta(days=h))
                a=r[["low95","low80","forecast","high80","high95"]].to_numpy()
                self.assertTrue(np.isfinite(a).all() and (np.diff(a,axis=1)>=0).all())
                self.assertGreaterEqual(a.min(),0)
                if key in f.RATES:
                    self.assertLessEqual(a.max(),100)
                self.assertTrue(m.coverage95.ge(m.coverage80).all())
                self.assertEqual(m.selected.sum(),1)

    def test_chronology(self):
        early=self.t.iloc[:154]
        first=f.forecast(early,"gmv")[0]
        changed=self.t.copy()
        changed.iloc[154:,0]=1e12
        pd.testing.assert_frame_equal(first,f.forecast(changed.iloc[:154],"gmv")[0])
        m=f.forecast(self.t,"gmv",14)[1]
        changed=self.t.copy()
        changed.iloc[-14:,0]=1e12
        later=f.forecast(changed,"gmv",14)[1]
        np.testing.assert_allclose(m.selection_mae,later.selection_mae)
        self.assertFalse(m.final_four_mae.equals(later.final_four_mae))

    def test_insufficient(self):
        for t in [self.t.iloc[:60],self.t.drop(self.t.index[14]),self.t.assign(gmv=np.nan)]:
            with self.assertRaises(ValueError):
                f.forecast(t,"gmv")

