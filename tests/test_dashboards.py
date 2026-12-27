import os
import sys
import unittest
from unittest.mock import patch

import pandas as pd
import httpx
from streamlit.testing.v1 import AppTest

from backend import dashboard as dash, database


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data,cls.bounds,cls.traffic,cls.study=dash.load('internal')

    def test_day_two(self):
        t=dash.aggregate(self.data).iloc[0]
        with database.connect() as db:
            def day2(n):
                query=next(database.ROOT.glob(f'sql/questions/q{n:02}*.sql')).read_text()
                return db.execute(query).fetchall()
            self.assertEqual((t.orders,t.gmv),day2(1)[0])
            self.assertEqual(self.data[self.data.campaign.notna()].restaurant_id.nunique(),day2(2)[0][0])
            self.assertEqual((t.clicks,t.impressions,t.ctr),day2(3)[0])
            self.assertEqual(t.credited,day2(4)[0][1])
            self.assertAlmostEqual(t.conversion,100*t.credited/t.clicks)
            self.assertAlmostEqual(t.spend,float(day2(5)[0][0]))
            self.assertEqual(t.revenue,day2(6)[0][0])
            self.assertAlmostEqual(t.roas,day2(6)[0][2])
            for name,n,col in [('city',7,'ctr'),('cuisine',8,'conversion')]:
                grouped=dash.aggregate(self.data,name).sort_values(col,ascending=False)
                self.assertEqual(grouped[name].tolist(),[x[0] for x in day2(n)])
                for actual,ref in zip(grouped[col],day2(n)):
                    self.assertAlmostEqual(actual,ref[3])
            self.assertEqual(dash.aggregate(self.data,'restaurant_id').sort_values('spend').iloc[-1].restaurant_id,day2(12)[0][0])
            self.assertAlmostEqual(dash.aggregate(self.data,'week').gmv.sum(),t.gmv)

    def test_study(self):
        folder=database.ROOT/'analysis/results'
        ref=pd.read_csv(folder/'incrementality_results.csv').set_index('measure')
        self.assertAlmostEqual(self.study.iroas,ref.loc['incremental_roas','estimate'])
        for row in pd.read_csv(folder/'week21_results.csv').itertuples():
            d=self.data if row.city=='India' else self.data[self.data.city==row.city]
            changes=dash.changes(d,'city')
            self.assertEqual(changes.w20.sum(),row.gmv_20)
            self.assertEqual(changes.w21.sum(),row.gmv_21)
            for actual,expected in zip(dash.bridge(d,self.traffic),
                    [row.sessions_effect_inr,row.conversion_effect_inr,row.aov_effect_inr]):
                self.assertAlmostEqual(actual,expected,places=4)

    @patch.dict(os.environ,TOMATO_RESTAURANT_ID='RCHE093', TOMATO_DEMO_MODE='false')
    def test_scope(self):
        for rid in ['RBEN001',None,'',"' OR TRUE"]:
            with self.assertRaises(PermissionError):
                dash.load('restaurant',rid)
        d,_,traffic,study=dash.load('restaurant','RCHE093')
        self.assertEqual(set(d.restaurant_id),{'RCHE093'})
        self.assertIsNone(traffic)
        self.assertIsNone(study)
        self.assertAlmostEqual(d.spend.sum(),40783.67)
        a=AppTest.from_file(str(database.ROOT/'frontend/app.py'),default_timeout=40)
        a.query_params['restaurant_id']='RBEN001'
        with patch.object(sys,'argv',['app.py','restaurant']):
            a.run()
            self.assertFalse(a.exception)
            self.assertIn('RCHE093',a.subheader[0].value)
            self.assertFalse(a.multiselect or a.text_input)

    @patch.object(sys,'argv',['app.py'])
    def test_filters(self):
        first,last=self.bounds
        d=dash.select(self.data,'2026-08-24','2026-08-30',{'city':['Kolkata'],'cuisine':['Pizza']})
        self.assertEqual(d.gmv.sum(),305921)
        ads=self.data[self.data.campaign=='CMP0161']
        subset=dash.select(self.data,first,last,{'campaign':['CMP0161']})
        self.assertEqual(subset.credited.sum(),472)
        self.assertEqual(set(subset.restaurant_id),set(ads.restaurant_id))
        self.assertEqual(subset.gmv.sum(),self.data[self.data.restaurant_id.isin(ads.restaurant_id)].gmv.sum())
        self.assertTrue(dash.select(self.data,first,last,{'city':['Delhi'],'campaign':['CMP0161']}).empty)
        a=AppTest.from_file(str(database.ROOT/'frontend/app.py'),default_timeout=40).run()
        self.assertFalse(a.exception)
        a.multiselect[0].select('Kolkata').run()
        self.assertEqual(a.metric[3].value,'—')
        a.button[0].click().run()
        self.assertEqual(a.metric[0].value,'₹440,228,493.00')
        for section in ['Advertising','Cities & cuisines','Campaigns','Restaurants','Incrementality','Week 21','Metric definitions','AI analyst']:
            a.sidebar.radio[0].set_value(section).run()
            self.assertFalse(a.exception)
        with patch('frontend.components.analyst.ask',side_effect=httpx.ConnectError('offline')):
            a.text_input[0].set_value('Total GMV')
            next(b for b in a.button if b.label=='Ask analyst').click().run()
            self.assertIn('No answer received',a.error[0].value)
            self.assertFalse(a.code)

    def test_no_ads(self):
        d=self.data[self.data.day_<'2026-05-01']
        t=dash.aggregate(d).iloc[0]
        self.assertGreater(t.gmv,0)
        self.assertEqual(t.spend,0)
        self.assertTrue(t[['ctr','conversion','roas']].isna().all())



    def test_prior_and_privacy(self):
        from datetime import date
        self.assertIsNone(dash.previous(self.data,self.bounds,{},self.bounds))
        start,stop,previous=dash.previous(self.data,(date(2026,8,24),date(2026,8,30)),{},self.bounds)
        self.assertEqual((start,stop),(date(2026,8,17),date(2026,8,23)))
        self.assertEqual(previous.gmv,17249386)
        self.assertEqual(dash.snapshot(self.data).advertisers,411)
        for rid in ["RCHE093","RBEN001"]:
            with patch.dict(os.environ,TOMATO_RESTAURANT_ID=rid):
                d,_,_,_=dash.load("restaurant",rid)
                self.assertEqual(set(d.restaurant_id),{rid})
                row=dash.snapshot(d)
                self.assertAlmostEqual(row.cpa,row.spend/row.credited)
                self.assertEqual(row.revenue,self.data[self.data.restaurant_id==rid].revenue.sum())
