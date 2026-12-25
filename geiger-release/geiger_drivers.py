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

import re, struct, sys, time
from collections import deque
import serial
import serial.tools.list_ports

NAMES = {'fs5000': 'Bosean FS-5000 (stock firmware)', 'gmc': 'GQ GMC series',
         'radpro': 'Rad Pro firmware', 'mightyohm': 'MightyOhm Geiger Counter',
         'radiacode': 'RadiaCode 10x (USB)'}
OPT = {}

def open_port(name, baud, timeout=1.5):
    return serial.Serial(name, baud, timeout=timeout, exclusive=True)

def is_fs5000(name, live_re, make_packet):
    try:
        with open_port(name, 115200, 0.2) as p:
            time.sleep(1.2)
            p.reset_input_buffer()
            p.write(make_packet(bytes([0x0e, 0x01])))
            data, end = b'', time.time() + 4
            while time.time() < end and not live_re.search(data):
                data += p.read(p.in_waiting or 1)
            p.write(make_packet(bytes([0x0e, 0x00])))
            p.flush()
            return bool(live_re.search(data))
    except (serial.SerialException, OSError) as e:
        print(f'  {name}: {e}')
        return False

def choose(args, live_re, make_packet):
    OPT.update(baud=args.baud, cpm_per_usv=args.cpm_per_usv)
    ports = list(serial.tools.list_ports.comports())
    device, port = args.device, args.port
    if not device:
        for p in ports:
            if (p.vid, p.pid) == (0x1A86, 0x7523) and (not port or p.device == port):
                print(f'[auto] testing {p.device} for an FS-5000...')
                if is_fs5000(p.device, live_re, make_packet):
                    print(f'[auto] FS-5000 on {p.device}')
                    return 'fs5000', p.device
        keys = list(NAMES)
        print('\nNo FS-5000 found. Select your counter:')
        for i, k in enumerate(keys, 1):
            print(f'  {i}. {NAMES[k]}')
        pick = input('  Number: ').strip()
        if not pick.isdigit() or not 1 <= int(pick) <= len(keys):
            sys.exit('no device selected')
        device = keys[int(pick) - 1]
    if device == 'radiacode':
        return device, 'usb'
    if not port:
        if len(ports) == 1:
            port = ports[0].device
        else:
            for p in ports:
                print(f'  {p.device}  {p.description}')
            port = input('  Port: ').strip()
    if not port:
        sys.exit('no port selected')
    return device, port

# Each driver yields (cps, cpm, usv_h, extra_fields)

def gmc_points(cfg):
    for fmt in ('<f', '>f'):
        pts = []
        for off in (8, 14, 20):
            cpm = int.from_bytes(cfg[off:off + 2], 'big')
            usv = struct.unpack(fmt, cfg[off + 2:off + 6])[0] if len(cfg) >= off + 6 else 0
            if cpm and 1e-4 < usv / cpm < 0.1:
                pts.append((cpm, usv))
        if len(pts) == 3:
            return [(0, 0.0)] + sorted(pts)
    return None

def interpolate(pts, cpm):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if cpm <= x1 or x1 == pts[-1][0]:
            return y0 + (cpm - x0) * (y1 - y0) / max(x1 - x0, 1)

def gmc(name, stop):
    for baud in ([OPT['baud']] if OPT['baud'] else [115200, 57600]):
        p = open_port(name, baud)
        p.write(b'<HEARTBEAT0>>')
        time.sleep(1.2)
        p.reset_input_buffer()
        p.write(b'<GETVER>>')
        time.sleep(0.5)
        version = p.read(p.in_waiting or 1)
        if version.startswith(b'GMC'):
            break
        p.close()
    else:
        raise RuntimeError('no GMC reply to GETVER, try --baud')
    with p:
        p.write(b'<GETCFG>>')
        time.sleep(1)
        cfg = p.read(p.in_waiting or 1)
        pts = None if OPT['cpm_per_usv'] else gmc_points(cfg)
        if not pts and not OPT['cpm_per_usv']:
            raise RuntimeError('cannot read calibration, restart with --cpm-per-usv for your tube')
        print(f'[gmc] {version!r} calibration: {pts or OPT["cpm_per_usv"]}')
        p.reset_input_buffer()
        p.write(b'<GETCPS>>')
        time.sleep(0.5)
        width = 4 if p.in_waiting >= 4 else 2
        p.reset_input_buffer()
        p.write(b'<HEARTBEAT1>>')
        window, polling = deque(maxlen=60), False
        try:
            while not stop.is_set():
                if polling:
                    time.sleep(1)
                    p.reset_input_buffer()
                    p.write(b'<GETCPS>>')
                raw = p.read(width)
                if len(raw) != width:
                    if not polling:
                        print('\n[gmc] no heartbeat, polling instead')
                        p.write(b'<HEARTBEAT0>>')
                        polling = True
                    continue
                cps = int.from_bytes(raw, 'big') & (0x3FFF if width == 2 else 0xFFFFFFFF)
                window.append(cps)
                cpm = round(sum(window) * 60 / len(window))
                usv = interpolate(pts, cpm) if pts else cpm / OPT['cpm_per_usv']
                yield cps, cpm, usv, {'cpm_window_s': len(window)}
        finally:
            p.write(b'<HEARTBEAT0>>')
            p.flush()

def radpro(name, stop):
    with open_port(name, OPT['baud'] or 115200) as p:
        def get(key):
            p.reset_input_buffer()
            p.write(f'GET {key}\r\n'.encode())
            reply = p.readline().decode('ascii', 'replace').strip()
            if not reply.startswith('OK '):
                raise RuntimeError(f'GET {key}: {reply!r}')
            return reply[3:]
        time.sleep(1.2)
        print('[radpro]', get('deviceId'))
        sens = OPT['cpm_per_usv'] or float(get('tubeSensitivity'))
        last, due = int(get('tubePulseCount')), time.monotonic()
        while not stop.is_set():
            due += 1
            time.sleep(max(0, due - time.monotonic()))
            count = int(get('tubePulseCount'))
            cps, last = (count - last) % 2**32, count
            cpm = float(get('tubeRate'))
            yield cps, round(cpm), cpm / sens, {'device_time': int(get('deviceTime'))}

def mightyohm(name, stop):
    rx = re.compile(rb'CPS, (\d+), CPM, (\d+), uSv/hr, ([\d.]+), (SLOW|FAST|INST)')
    with open_port(name, OPT['baud'] or 9600) as p:
        while not stop.is_set():
            m = rx.search(p.readline())
            if m:
                yield int(m[1]), int(m[2]), float(m[3]), {'mode': m[4].decode()}

def radiacode(name, stop):
    try:
        from radiacode import RadiaCode, RealTimeData
    except ImportError:
        raise RuntimeError('install it first: pip install radiacode')
    with RadiaCode() as dev:
        while not stop.is_set():
            for r in dev.data_buf():
                if isinstance(r, RealTimeData):
                    yield (round(r.count_rate), round(r.count_rate * 60), r.dose_rate * 10000,
                           {'count_rate': r.count_rate, 'device_time': r.dt.isoformat()})
            time.sleep(1)

def runner(device, fs5000_run, danger):
    if device == 'fs5000':
        return lambda *a: fs5000_run(*a)
    def run(port_name, clock, log, live, spike, quiet, stop, *extra):
        dose, seq, prev = 0.0, 0, None
        try:
            for cps, cpm, usv, more in globals()[device](port_name, stop):
                wall_ns, mono_ns = clock.now()
                if prev is not None:
                    dose += usv * min(mono_ns - prev, 5e9) / 3.6e12
                prev, seq = mono_ns, seq + 1
                rec = {'seq': seq, 'wall_ns': wall_ns, 'wall_iso': clock.format_wall_ns(wall_ns),
                       'mono_ns': mono_ns, 'dr': round(usv, 4), 'cpm': cpm, 'cps': cps,
                       'dose': round(dose, 6), 'dose_source': 'host, this session',
                       'device': device, **more}
                log.write(rec)
                live.write(rec)
                if not quiet:
                    flag = '!!! DANGEROUS !!!' if usv >= danger else ''
                    print(f"\r  {rec['wall_iso'][11:19]}  {usv:7.4f} uSv/h  CPS={cps:>4}  CPM={cpm:>5}  {flag}   ",
                          end='', flush=True)
        except Exception as e:
            if not stop.is_set():
                print(f'\n[{device}] error: {type(e).__name__}: {e}')
    return run
