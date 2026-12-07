import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zoneinfo import ZoneInfo
from openpyxl import Workbook
from engine import COLUMNS, read_plan, prepare, classify, write_one, unix, Wialon

class Fake:
    def __init__(self, fail=False):
        self.events = []
        self.writes = 0
        self.fail = fail
    def history(self, resources, until):
        return {(7,2):self.events.copy()}
    def bind(self, row, assign):
        self.writes += 1
        if self.fail and not assign:
            raise TimeoutError('timeout')
        self.events.append((row['a' if assign else 'b'], row['uid'] if assign else 0))

class Tests(unittest.TestCase):
    row = dict(a=10,b=20,uid=9,key=(7,2))
    def test_timezone(self):
        z=ZoneInfo('Europe/Belgrade')
        for stamp, hour in [('15.01.2026 08:00:00',7),('15.07.2026 08:00:00',6)]:
            self.assertEqual(datetime.fromtimestamp(unix(stamp,z),ZoneInfo('UTC')).hour,hour)
        for stamp in ['29.03.2026 02:30:00','25.10.2026 02:30:00','03/04/2026']:
            with self.assertRaises(ValueError): unix(stamp,z)
    def test_xlsx(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'plan.xlsx'
            w=Workbook();s=w.active;s.append(list(reversed(COLUMNS)))
            s.append([datetime(2025,6,1,17),'01.06.2025 09:00:00','Vozač A','001'])
            s.append(['01.06.2025 16:00:00','01.06.2025 10:00:00','Vozač B','001'])
            s.append(['x','x','D','002'])
            w.save(p)
            plan=read_plan(p,'Europe/Belgrade')
            self.assertEqual(plan[0]['unit'],'001')
            prepare(plan,({'001':[9]},{'Vozač A':[(7,2)],'Vozač B':[(7,3)]},[7]),{})
            self.assertIn('Preklapanje',plan[0]['status'])
            self.assertEqual(plan[0]['status'],plan[1]['status'])
            self.assertNotIn(plan[2]['status'],('Učitan','Spremno'))
    def test_existing(self):
        api=Fake()
        self.assertEqual(write_one(api,self.row,[7]),'Potvrđeno')
        self.assertEqual(write_one(api,self.row,[7]),'Već upisano')
        self.assertEqual(api.writes,2)
    def test_partial(self):
        api=Fake(True)
        with self.assertRaises(TimeoutError): write_one(api,self.row,[7])
        with self.assertRaises(ValueError): write_one(api,self.row,[7])
        self.assertEqual(api.writes,2)
    def test_competing(self):
        for hist in [{(8,3):[(1,9)]},{(7,2):[(1,8)]},{(8,3):[(15,9),(16,0)]},
                     {(7,2):[(2,8),(10,9),(20,0)]}]:
            self.assertEqual(classify(self.row,hist),'Sukob u istoriji')
    def test_login_and_logout(self):
        api=Wialon()
        with patch.object(api,'call',return_value={}):
            with self.assertRaises(ValueError): api.login('test')
        with patch.object(api,'call',return_value={'eid':'session'}): api.login('test')
        with patch.object(api,'call',side_effect=TimeoutError):
            with self.assertRaises(TimeoutError): api.logout()
        self.assertIsNone(api.sid)
    def test_bad_headers(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'bad.xlsx'
            w=Workbook();w.active.append(['Vozilo']);w.save(p)
            with self.assertRaises(ValueError): read_plan(p,'Europe/Belgrade')

if __name__=='__main__':
    unittest.main()
