"""Download Seoul's publicly offered CSV; no API key or private endpoint needed."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'https://data.seoul.go.kr/dataList/OA-21275/S/1/datasetView.do'
DOWNLOAD = 'https://datafile.seoul.go.kr/bigfile/iot/sheet/csv/download.do'


def normalize(rows, year):
    apartments, trades, excluded = {}, [], Counter()
    required = {'자치구명', '법정동명', '건물명', '계약일', '물건금액(만원)', '건물면적(㎡)', '취소일', '건물용도', '권리구분', '본번', '부번', '층', '건축년도'}
    if not required.issubset(set(rows.fieldnames or [])):
        raise ValueError('CSV schema changed or response is not a transaction CSV. Existing data was preserved.')
    total = 0
    for index, row in enumerate(rows):
        total += 1
        if row['건물용도'].strip() != '아파트':
            excluded['nonApartment'] += 1
            continue
        if row['취소일'].strip():
            excluded['cancelled'] += 1
            continue
        if row['권리구분'].strip():
            excluded['rights'] += 1
            continue
        try:
            date = datetime.strptime(row['계약일'].strip(), '%Y%m%d').date().isoformat()
            price = int(float(row['물건금액(만원)'].replace(',', '')))
            area = float(row['건물면적(㎡)'])
            floor = int(float(row['층']))
            built = int(row['건축년도'] or 0)
            if price <= 0 or area <= 0 or not row['건물명'].strip():
                raise ValueError('Invalid transaction')
        except (ValueError, TypeError):
            excluded['invalid'] += 1
            continue
        district, dong, name = (row[key].strip() for key in ['자치구명', '법정동명', '건물명'])
        lot = str(int(row['본번'] or 0))
        if int(row['부번'] or 0):
            lot += '-' + str(int(row['부번']))
        if row.get('지번구분명', '').strip() == '산':
            lot = '산' + lot
        address = f'서울특별시 {district} {dong} {lot}'
        apt_id = hashlib.sha256(f'{address}|{name}'.encode()).hexdigest()[:16]
        apartments[apt_id] = {'id': apt_id, 'name': name, 'district': district, 'dong': dong, 'address': address, 'year': built}
        trades.append({'id': f'{year}-{index}', 'apt': apt_id, 'date': date, 'price': price, 'area': area, 'floor': floor})
    if not trades:
        raise ValueError('No apartment transactions found. Existing data was preserved.')
    trades.sort(key=lambda t: (t['date'], t['id']), reverse=True)
    return {'meta': {'source': SOURCE, 'downloadedAt': datetime.now(timezone.utc).isoformat(), 'year': year,
                     'minDate': min(t['date'] for t in trades), 'maxDate': max(t['date'] for t in trades),
                     'excludedCancelled': excluded['cancelled'], 'excluded': dict(excluded), 'total': total,
                     'priceUnit': '만원', 'scope': '서울 아파트 매매 / 접수연도 기준',
                     'mapLocation': '자치구 중심점, 개별 단지 좌표 아님'},
            'apartments': sorted(apartments.values(), key=lambda a: a['id']), 'trades': trades}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--year', type=int, default=datetime.now().year)
    parser.add_argument('--input', type=Path, help='Optional previously downloaded official CP949 CSV')
    args = parser.parse_args()
    if args.year < 2006 or args.year > datetime.now().year:
        parser.error('Year must be between 2006 and the current year.')
    if args.input:
        with args.input.open(encoding='cp949', newline='') as stream:
            result = normalize(csv.DictReader(stream), args.year)
    else:
        # Parameters are from the public CSV download form on Seoul Open Data.
        params = {'srvType': 'S', 'infId': 'OA-21275', 'serviceKind': '0', 'pageNo': '1',
                  'ssUserId': 'SAMPLE_VIEW', 'strWhere': '', 'strOrderby': 'CTRT_DAY DESC',
                  'filterCol': 'RCPT_YR', 'txtFilter': str(args.year)}
        request = urllib.request.Request(DOWNLOAD, data=urllib.parse.urlencode(params).encode())
        print(f'Downloading official Seoul transactions for receipt year {args.year}...', flush=True)
        with urllib.request.urlopen(request, timeout=120) as response:
            with io.TextIOWrapper(response, encoding='cp949', newline='') as stream:
                result = normalize(csv.DictReader(stream), args.year)
    output = ROOT / 'public' / 'data' / 'market.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix('.tmp')
    temporary.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    temporary.replace(output)
    print(f"Saved {len(result['trades']):,} transactions / {len(result['apartments']):,} apartments")
    print(json.dumps(result['meta'], ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
