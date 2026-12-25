# CTW GEIGER SCOPE SCIENTIFIC USE LICENSE, Version 1.0
# Copyright (c) 2026 Christopher T. Williams. All rights reserved.
#
# 1. SCOPE. "Software" means the source code, pages, scripts and documentation
# in this package that the copyright holder owns. "Licensor" means Christopher
# T. Williams. Third-party libraries, fonts, sounds and images are excluded and
# remain under their owners' terms.
#
# 2. ACCEPTANCE. Using, copying, modifying or distributing the Software means
# you accept this License. Without acceptance you have no right to do so.
#
# 3. PERMITTED USE. Licensor grants you a limited, non-exclusive, royalty-free,
# non-transferable, revocable license to use, copy and modify the Software
# solely for noncommercial scientific research, education and personal study.
#
# 4. COMMERCIAL USE PROHIBITED. No commercial use is permitted without the
# Licensor's prior written consent, signed by the Licensor. Commercial use
# includes selling, renting, sublicensing or hosting the Software for a fee;
# including it in a product or paid service; using it in paid consulting,
# testing, monitoring or investigation; and any use by or for a for-profit
# organization in the course of its business.
#
# 5. REDISTRIBUTION. You may share copies, modified or not, only free of
# charge, only under this License, and only if every copy keeps this full
# License text, all copyright notices and the file headers. You may not remove,
# alter or relicense them.
#
# 6. MODIFICATIONS. Modified files must state prominently who changed them,
# when, and what was changed. Modified versions must not be presented as the
# original or as endorsed by the Licensor.
#
# 7. ATTRIBUTION. Publications, presentations, datasets and reports that rely
# on the Software must credit "CTW Geiger Scope, Christopher T. Williams" and
# state the version used and any modifications. Your own measurement data and
# results remain yours.
#
# 8. RESERVATION OF RIGHTS. All rights not expressly granted are reserved. No
# trademark license is granted, and no patent license is granted by
# implication, estoppel or otherwise.
#
# 9. NOT A CERTIFIED INSTRUMENT. The Software is research software. It is not
# certified for radiation protection, safety, medical, regulatory or
# evidentiary use. Do not rely on it to protect life, health or property. You
# are responsible for calibration and for validating all results.
#
# 10. NO WARRANTY. THE SOFTWARE IS PROVIDED "AS IS" AND "AS AVAILABLE",
# WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE, ACCURACY AND NONINFRINGEMENT.
#
# 11. LIMITATION OF LIABILITY. TO THE MAXIMUM EXTENT PERMITTED BY LAW, THE
# LICENSOR IS NOT LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
# CONSEQUENTIAL OR PUNITIVE DAMAGES, OR FOR LOSS OF DATA, PROFIT OR USE,
# ARISING FROM THE SOFTWARE OR THIS LICENSE, UNDER ANY THEORY.
#
# 12. TERMINATION. Your rights end automatically if you breach this License.
# You must then stop using the Software and destroy your copies. Sections 4 and
# 8 through 14 survive termination.
#
# 13. ENFORCEMENT AND LAW. Breach may cause irreparable harm, and the Licensor
# may seek injunctive relief in addition to other remedies. California law
# governs, without regard to conflict of law rules. Where jurisdiction allows,
# disputes are heard in the state or federal courts serving Riverside County,
# California.
#
# 14. GENERAL. If any provision is unenforceable, the rest remains in effect.
# Failure to enforce a provision does not waive it. This is the entire license
# for the Software.
#
# Requests for written consent: https://github.com/xxxDEV1xxx

import argparse, hashlib, json, pathlib, subprocess, sys, time, urllib.request
from datetime import datetime, timezone

ap = argparse.ArgumentParser(description='Timestamp and verify geiger logs')
ap.add_argument('--data', default=str(pathlib.Path(__file__).parent / 'data'))
ap.add_argument('--tsa', default='https://freetsa.org/tsr')
ap.add_argument('--every', type=int, help='repeat every N seconds')
ap.add_argument('--verify', action='store_true')
ap.add_argument('--cafile')
ap.add_argument('--untrusted')
a = ap.parse_args()
root = pathlib.Path(a.data).resolve()
store = root / 'anchors'
store.mkdir(parents=True, exist_ok=True)

def digest(path, size=None):
    h, left = hashlib.sha256(), path.stat().st_size if size is None else size
    n = left
    with open(path, 'rb') as f:
        while left:
            block = f.read(min(left, 1 << 20))
            if not block:
                break
            h.update(block)
            left -= len(block)
    return n, h.hexdigest()

def clock():
    for cmd in (['chronyc', 'tracking'], ['timedatectl', 'show'], ['w32tm', '/query', '/status']):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if r.returncode == 0:
                return r.stdout
        except (OSError, subprocess.TimeoutExpired):
            pass
    return 'clock status unavailable'

def manifests():
    return sorted(store.glob('manifest_*.json'))

def stamp():
    files = {}
    for pattern in ('master.jsonl', 'timelog.jsonl', 'serial_*.jsonl.gz'):
        for p in root.rglob(pattern):
            files[p.relative_to(root).as_posix()] = digest(p)
    if not files:
        print('no logs found in', root)
        return
    old = manifests()
    now = datetime.now(timezone.utc)
    m = store / f"manifest_{now.strftime('%Y%m%dT%H%M%S%f')}.json"
    m.write_text(json.dumps({'host_utc': now.isoformat(), 'files': files, 'clock': clock(),
                             'code': {p.name: digest(p)[1] for p in sorted(pathlib.Path(__file__).parent.iterdir())
                                      if p.suffix in ('.py', '.html')},
                             'previous': digest(old[-1])[1] if old else None}, indent=1))
    try:
        q = m.with_suffix('.tsq')
        subprocess.run(['openssl', 'ts', '-query', '-data', str(m), '-sha256', '-cert', '-out', str(q)],
                       check=True, capture_output=True)
        req = urllib.request.Request(a.tsa, q.read_bytes(), {'Content-Type': 'application/timestamp-query'})
        with urllib.request.urlopen(req, timeout=30) as r:
            m.with_suffix('.tsr').write_bytes(r.read())
        print('stamped', m.name, len(files), 'files')
    except Exception as e:
        print('NOT STAMPED', m.name, e)

def verify():
    if not a.cafile or not a.untrusted:
        sys.exit('--verify needs --cafile cacert.pem --untrusted tsa.crt')
    bad, prev = 0, None
    for m in manifests():
        d = json.loads(m.read_text())
        problems = []
        if d['previous'] != prev:
            problems.append('chain to previous manifest broken')
        prev = digest(m)[1]
        for name, (size, sha) in d['files'].items():
            p = root / name
            if not p.is_file() or p.stat().st_size < size or digest(p, size)[1] != sha:
                problems.append('changed or missing: ' + name)
        r = subprocess.run(['openssl', 'ts', '-verify', '-data', str(m), '-in', str(m.with_suffix('.tsr')),
                            '-CAfile', a.cafile, '-untrusted', a.untrusted], capture_output=True)
        if r.returncode:
            problems.append('no valid outside timestamp')
        bad += bool(problems)
        if d.get('code') != globals().get('last_code', d.get('code')):
            print('  note: software changed before', m.name)
        globals()['last_code'] = d.get('code')
        print(m.name, 'OK' if not problems else problems)
    import gzip
    for p in sorted(root.rglob('serial_*.jsonl.gz')):
        n, state = 0, 'OK'
        try:
            with gzip.open(p, 'rt', encoding='utf-8') as f:
                last = hashlib.sha256(f.readline().rstrip('\n').encode()).hexdigest()
                for n, line in enumerate(f, 1):
                    rec = json.loads(line)
                    h = rec.pop('hash', None)
                    if h is None and n == 1:
                        state = 'older log, not chained'
                        break
                    body = json.dumps(rec, sort_keys=True, separators=(',', ':'))
                    if rec.get('prev') != last or hashlib.sha256(body.encode()).hexdigest() != h:
                        state = f'BROKEN at record {n}'
                        break
                    last = h
        except (OSError, EOFError, ValueError) as e:
            state = f'UNREADABLE after record {n}: {e}'
        bad += state.startswith(('BROKEN', 'UNREADABLE'))
        print(p.name, n, 'records', state)
    print(len(manifests()), 'manifests,', bad, 'with problems')
    sys.exit(1 if bad or not manifests() else 0)

if a.verify:
    verify()
while True:
    stamp()
    if not a.every:
        break
    time.sleep(a.every)
