"""Uvoz rasporeda i provera istorijskih dodela."""
import json
import os
import re
import time
from collections import defaultdict
from contextlib import closing
from datetime import datetime, timezone
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, build_opener, Request
from urllib.error import URLError
from zipfile import ZipFile
from zoneinfo import ZoneInfo
from openpyxl import load_workbook

COLUMNS = ('Vozilo', 'Vozač', 'Početak dodele', 'Kraj dodele')
FORMAT = '%d.%m.%Y %H:%M:%S'


def unix(value, zone):
    if isinstance(value, str) and re.fullmatch(r'\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}:\d{2}', value.strip()):
        value = datetime.strptime(value.strip(), FORMAT)
    if not isinstance(value, datetime) or value.tzinfo or value.microsecond:
        raise ValueError('Očekuje se datum i vreme do sekunde.')
    candidates = set()
    for fold in (0, 1):
        aware = value.replace(tzinfo=zone, fold=fold)
        utc = aware.astimezone(timezone.utc)
        if utc.astimezone(zone).replace(tzinfo=None) == value:
            candidates.add(int(utc.timestamp()))
    if len(candidates) != 1:
        raise ValueError('Nepostojeće ili dvosmisleno vreme pri promeni sata.')
    result = candidates.pop()
    if not 0 < result <= 4294967295:
        raise ValueError('Vreme je van opsega API-ja.')
    return result


def read_plan(path, zone_name):
    zone = ZoneInfo(zone_name)
    with ZipFile(path) as archive:
        if sum(i.file_size for i in archive.infolist()) > 32_000_000:
            raise ValueError('Excel je prevelik za uvoz (32 MB raspakovan).')
    with closing(load_workbook(path, read_only=True, keep_links=False)) as book:
        sheet = book.worksheets[0]
        sheet.reset_dimensions()
        rows = sheet.iter_rows(values_only=True)
        header = [str(c).strip() for c in next(rows, ())]
        if any(header.count(c) != 1 for c in COLUMNS):
            raise ValueError('Na prvom listu su potrebna jedinstvena zaglavlja: ' + ', '.join(COLUMNS))
        indexes = [header.index(c) for c in COLUMNS]
        plan = []
        for number, cells in enumerate(rows, 2):
            if number > 10001:
                raise ValueError('Najviše 10.000 redova po fajlu.')
            if all(c is None for c in cells):
                continue
            unit, driver, start, end = [cells[i] if i < len(cells) else None for i in indexes]
            row = dict(number=number, unit=unit, driver=driver, start=start, end=end, status='Učitan')
            plan.append(row)
            try:
                if not all(isinstance(v, str) and v.strip() and not v.startswith('=') for v in (unit, driver)):
                    raise ValueError('Nedostaje naziv vozila ili vozača ili ćelija sadrži formulu.')
                row['unit'], row['driver'] = unit.strip(), driver.strip()
                row['a'], row['b'] = unix(start, zone), unix(end, zone)
                if row['a'] >= row['b'] or row['b'] > time.time():
                    raise ValueError('Potreban je završen interval sa krajem posle početka.')
            except (ValueError, OverflowError) as exc:
                row['status'] = str(exc)
        if not plan:
            raise ValueError('Plan nema dodela.')
        return plan


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Wialon:
    def __init__(self):
        self.url = os.environ.get('WIALON_API_URL', 'https://hst-api.wialon.com/wialon/ajax.html')
        parsed = urlsplit(self.url)
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError('WIALON_API_URL mora biti HTTPS adresa API-ja.')
        self.transport = build_opener(NoRedirect())
        self.sid = None

    def call(self, svc, **params):
        data = {'svc': svc, 'params': json.dumps(params)}
        if self.sid:
            data['sid'] = self.sid
        req = Request(self.url, data=urlencode(data).encode())
        try:
            with self.transport.open(req, timeout=25) as res:
                raw = res.read(32_000_001)
            if len(raw) > 32_000_000:
                raise ValueError('Odgovor je prevelik.')
            value = json.loads(raw)
        except (URLError, OSError, ValueError) as exc:
            raise RuntimeError(f'{svc}: veza ili API odgovor nisu potvrđeni.') from exc
        if isinstance(value, dict) and value.get('error'):
            raise RuntimeError(f"{svc}: Wialon greška {value['error']}")
        return value

    def login(self, token):
        value = self.call('token/login', token=token)
        if not isinstance(value, dict) or not isinstance(value.get('eid'), str) or not value['eid']:
            raise ValueError('Prijava nije vratila ID sesije.')
        self.sid = value['eid']

    def logout(self):
        try:
            if self.sid:
                self.call('core/logout')
        finally:
            self.sid = None

    def items(self, kind, flags):
        value = self.call('core/search_items', spec=dict(itemsType=kind, propName='sys_name',
                          propValueMask='*', sortType='sys_name'), force=1, flags=flags, **{'from':0,'to':0})
        items = value['items']
        if len(items) != value['totalItemsCount']:
            raise ValueError('Spisak objekata nije potpun.')
        return items

    def catalog(self):
        units, drivers = defaultdict(list), defaultdict(list)
        for obj in self.items('avl_unit', 1):
            units[obj['nm']].append(obj['id'])
        resources = []
        for obj in self.items('avl_resource', 257):
            resources.append(obj['id'])
            for d in obj.get('drvrs', {}).values():
                drivers[d['n']].append((obj['id'], d['id']))
        return units, drivers, resources

    def history(self, resources, until):
        histories = {}
        for rid in resources:
            response = self.call('resource/get_driver_bindings', resourceId=rid, unitId=0,
                                 driverId=0, timeFrom=0, timeTo=until)
            if response == []:
                response = {}
            if not isinstance(response, dict):
                raise ValueError('Neočekivan format istorije.')
            for did, events in response.items():
                pairs = []
                for e in events:
                    if type(e['t']) != int or type(e['u']) != int:
                        raise ValueError('Nepotpuna istorija dodela.')
                    pairs.append((e['t'], e['u']))
                pairs.sort()
                if len({t for t,u in pairs}) != len(pairs):
                    raise ValueError('Više događaja istog vozača u istoj sekundi. Proveri istoriju.')
                histories[rid, int(did)] = pairs
        return histories

    def bind(self, row, assign):
        rid, did = row['key']
        value = self.call('resource/bind_unit_driver', resourceId=rid, driverId=did,
                          unitId=row['uid'], time=row['a' if assign else 'b'], mode=int(assign))
        if value != {}:
            raise ValueError('Neočekivan odgovor na upis.')


def classify(row, histories):
    a, b, uid, key = row['a'], row['b'], row['uid'], row['key']
    own = histories.get(key, [])
    window = [(t,u) for t,u in own if a <= t <= b]
    exact = window == [(a,uid),(b,0)]
    for driver_key, events in histories.items():
        previous = 0
        for t,u in events:
            if t < a:
                previous = u
                continue
            if t > b:
                break
            if driver_key != key and (u == uid or previous == uid):
                return 'Sukob u istoriji'
            if driver_key == key and not exact:
                return 'Sukob u istoriji'
            if driver_key == key and previous and t == a:
                return 'Sukob u istoriji'
            previous = u
        if previous and (driver_key == key or previous == uid):
            return 'Sukob u istoriji'
    return 'Već upisano' if exact else 'Spremno'


def prepare(plan, catalog, histories):
    units, drivers, _ = catalog
    groups = defaultdict(list)
    for row in plan:
        if row['status'] != 'Učitan':
            continue
        # I red sa nepoznatim vozačem može da zauzme poznato vozilo u planu.
        for kind in ('unit', 'driver'):
            groups[kind, row[kind]].append(row)
        if len(units.get(row['unit'], [])) != 1 or len(drivers.get(row['driver'], [])) != 1:
            row['status'] = 'Vozilo ili vozač nema jedinstveno podudaranje'
            continue
        row['uid'], row['key'] = units[row['unit']][0], drivers[row['driver']][0]
        row['status'] = classify(row, histories)
    for rows in groups.values():
        furthest = None
        for row in sorted(rows, key=lambda r:r['a']):
            if furthest and row['a'] <= furthest['b']:
                row['status'] = furthest['status'] = 'Preklapanje ili zajednička granična sekunda u fajlu'
            if not furthest or row['b'] > furthest['b']:
                furthest = row


def write_one(api, row, resources):
    read = lambda: api.history(resources, row['b'])
    state = classify(row, read())
    if state == 'Već upisano':
        return state
    if state != 'Spremno':
        raise ValueError(state)
    api.bind(row, True)
    api.bind(row, False)
    if classify(row, read()) != 'Već upisano':
        raise ValueError('Istorija ne potvrđuje tačan početak i kraj.')
    return 'Potvrđeno'
