import csv
import io
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from sync_data import normalize

class NormalizationTests(unittest.TestCase):
    def test_cancellations_rights_and_other_buildings_are_excluded(self):
        columns = ['자치구명','법정동명','건물명','계약일','물건금액(만원)','건물면적(㎡)','취소일','건물용도','권리구분','본번','부번','층','건축년도']
        row = ['강남구','역삼동','테스트단지','20261101','105000','84.98','','아파트','','10','0','12','2000']
        stream = io.StringIO()
        writer = csv.writer(stream); writer.writerow(columns); writer.writerow(row)
        cancelled=row.copy(); cancelled[6]='20261102'; writer.writerow(cancelled)
        office=row.copy(); office[7]='오피스텔'; writer.writerow(office)
        rights=row.copy(); rights[8]='분양권'; writer.writerow(rights)
        other_address=row.copy(); other_address[9]='11'; writer.writerow(other_address)
        stream.seek(0); result=normalize(csv.DictReader(stream),2026)
        self.assertEqual(len(result['trades']),2)
        self.assertEqual(len(result['apartments']),2)
        self.assertEqual(result['meta']['excludedCancelled'],1)
        self.assertEqual(result['trades'][0]['price'],105000)
        self.assertEqual(result['trades'][0]['area'],84.98)

    def test_changed_schema_fails_closed(self):
        with self.assertRaises(ValueError):
            normalize(csv.DictReader(io.StringIO('unexpected\nvalue\n')),2026)

if __name__ == '__main__':
    unittest.main()
