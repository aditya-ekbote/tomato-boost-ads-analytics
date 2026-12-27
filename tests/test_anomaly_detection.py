import unittest
import numpy as np
import pandas as pd
from backend import anomaly_detection as a


class Replay(unittest.TestCase):
    def test_edge_cases(self):
        d=pd.DataFrame(dict(city="Test",segment="City",date=pd.date_range("2020-01-01",periods=56),gmv=100.,attempts=500))
        for frame in [d,d.head(5),d.assign(gmv=np.nan),d.assign(attempts=0),d.assign(gmv=0),d.assign(attempts=3)]:
            self.assertTrue(a.detect(a.baseline(frame,"gmv","attempts",100)).empty)
        d.loc[52,"gmv"]=1.
        x=a.baseline(d,"gmv","attempts",100)
        self.assertEqual(len(a.detect(pd.concat([x,x]))),1)
        self.assertEqual(len(a.detect(a.baseline(d.iloc[:53],"gmv","attempts",100))),1)
        self.assertTrue(a.peers(pd.DataFrame(dict(city=["x"],date=[1],attempts=[0],failed=[0],platform=["p"],app_version=["v"],payment_method=["m"]))).empty)

    def test_incident(self):
        x,p=a.candidates()
        alerts=a.detect(x)
        self.assertTrue(alerts.id.is_unique)
        k=alerts[(alerts.city=="Kolkata")&alerts.date.between("2026-08-24","2026-08-30")]
        self.assertTrue({"failure","gmv","conversion"}<=set(k.metric))
        self.assertIn("android / 7.4.0 / UPI",set(k.segment))
        self.assertFalse(((k.metric=="failure")&(k.date=="2026-08-30")).any())
        city,cells=a.investigate(x,p)
        self.assertTrue(len(cells)>0)
        self.assertTrue((alerts["sample"]>0).all())
        self.assertLess(len(a.detect(x,4)),len(alerts))

