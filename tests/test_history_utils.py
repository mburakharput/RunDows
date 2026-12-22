import unittest, tempfile, csv
from pathlib import Path
from rundows.utils.history import filter_events, export_events_csv

class TestHistory(unittest.TestCase):
    def setUp(self):
        self.events=[{'date':'2026-01-01','type':'install','detail':'Chrome','status':'Başarılı'},{'date':'2026-01-02','type':'backup','detail':'Belgeler','status':'Hata'}]
    def test_filter(self):
        self.assertEqual(len(filter_events(self.events,'chrome')),1)
        self.assertEqual(len(filter_events(self.events,state=1)),1)
        self.assertEqual(len(filter_events(self.events,state=2)),1)
    def test_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events.csv';export_events_csv(p,self.events)
            with p.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.reader(f))
            self.assertEqual(rows[1][2],'Chrome')

if __name__=='__main__':unittest.main()
