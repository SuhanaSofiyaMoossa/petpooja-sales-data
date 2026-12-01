from contextlib import closing
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import requests
import main

RECORD = {'Receipt number':'R1','Receipt Date':'2025-05-03','Invoice amount':'100.50','Tax amount':5,'Discount amount':10,'Net sale':95.5,'Transaction status':'SALE','Payment mode':'Cash','Order type':'Dine-in','Round off':0,'Transaction time':'12:00:00'}
CONFIG = {'API_URL':'https://example.invalid/sales','APP_KEY':'test','APP_SECRET':'test','ACCESS_TOKEN':'test','REST_ID':'test','FROM_DATE':'2025-05-03','TO_DATE':'2025-05-30','ALLOW_INSECURE_HTTP':'false'}
class Tests(unittest.TestCase):
    def test_mapping(self):
        row=main.map_record(main.extract_records({'data':[RECORD]})[0])
        self.assertEqual(row, ('R1','2025-05-03','12:00:00',100.5,5.,10.,0.,95.5,'Cash','Dine-in','SALE'))
    def test_unknown_structure(self):
        with self.assertRaises(ValueError): main.extract_records({'unexpected':1})
    def test_api_failure_payload(self):
        with self.assertRaises(ValueError): main.extract_records({'success':False,'data':[]})
    def test_missing_field(self):
        with self.assertRaises(ValueError): main.map_record({})
    def test_invalid_number(self):
        with self.assertRaises(ValueError): main.map_record(dict(RECORD, **{'Invoice amount':'NaN'}))
    def test_database_insert_and_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'test.db'; row=main.map_record(RECORD)
            self.assertEqual(main.store_sales([row],path),1)
            self.assertEqual(main.store_sales([row],path),1)
            with closing(sqlite3.connect(path)) as c:
                self.assertEqual(len(c.execute('PRAGMA table_info(sales_data)').fetchall()),12)
                self.assertEqual(c.execute('SELECT receipt_number, sale_amount FROM sales_data').fetchone(),('R1',100.5))
    def test_database_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'test.db'; main.store_sales([main.map_record(RECORD)],path)
            with self.assertRaises(sqlite3.Error): main.store_sales([('bad',)],path)
            with closing(sqlite3.connect(path)) as c: self.assertEqual(c.execute('SELECT COUNT(*) FROM sales_data').fetchone()[0],1)
    @patch.dict(os.environ,CONFIG)
    @patch('main.requests.Session')
    def test_fetch_and_retry_configuration(self, factory):
        session=factory.return_value.__enter__.return_value
        response=session.get.return_value; response.status_code=200; response.json.return_value={'data':[RECORD]}
        self.assertEqual(main.fetch_sales(),{'data':[RECORD]})
        self.assertEqual(session.mount.call_args_list[0].args[1].max_retries.total,3)
        self.assertFalse(session.get.call_args.kwargs['allow_redirects'])
    @patch.dict(os.environ,dict(CONFIG,API_URL='http://example.invalid'))
    def test_http_guard(self):
        with self.assertRaises(ValueError): main.fetch_sales()
    @patch('main.fetch_sales',side_effect=requests.ConnectionError('private URL'))
    @patch('main.store_sales')
    def test_failure_does_not_write(self,store,fetch):
        self.assertEqual(main.main(),1); store.assert_not_called()

if __name__=='__main__': unittest.main()
