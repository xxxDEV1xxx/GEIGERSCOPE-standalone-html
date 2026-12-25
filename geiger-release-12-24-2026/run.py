#!/usr/bin/env python3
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

import argparse, importlib.util, os, signal, subprocess, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--web-host', default='127.0.0.1')
ap.add_argument('--web-port', default='8088')
args, serial_args = ap.parse_known_args()

# first run on a new machine: make a private venv and install requirements
if not all(importlib.util.find_spec(n) for n in ('websockets', 'serial')):
    py = os.path.join(ROOT, '.venv', *(('Scripts', 'python.exe') if os.name == 'nt' else ('bin', 'python')))
    if os.path.abspath(sys.prefix) != os.path.join(ROOT, '.venv'):
        if not os.path.exists(py):
            subprocess.check_call([sys.executable, '-m', 'venv', os.path.join(ROOT, '.venv')])
        subprocess.check_call([py, '-m', 'pip', 'install', '-r', os.path.join(ROOT, 'requirements.txt')])
        sys.exit(subprocess.call([py, os.path.abspath(__file__)] + sys.argv[1:]))
    sys.exit('modules still missing after install')

os.makedirs(os.path.join(ROOT, 'data'), exist_ok=True)
logpath = os.path.join(ROOT, 'data', 'server.log')
env = dict(os.environ, GEIGER_HOST=args.web_host, GEIGER_PORT=args.web_port, PYTHONIOENCODING='utf-8')
with open(logpath, 'a') as log:
    server = subprocess.Popen([sys.executable, '-u', os.path.join(ROOT, 'geiger_live_server.py')],
                              env=env, stdout=log, stderr=log, start_new_session=True)
anchor = None
try:
    time.sleep(2)
    if server.poll() is not None:
        sys.exit('server failed to start, see ' + logpath)
    print(f'Scope: http://{args.web_host}:{args.web_port}/   (server log: {logpath})')
    anchor_cmd = [sys.executable, '-u', os.path.join(ROOT, 'anchor.py')]
    with open(os.path.join(ROOT, 'data', 'anchor.log'), 'a') as alog:
        anchor = subprocess.Popen(anchor_cmd + ['--every', '600'], stdout=alog, stderr=alog, start_new_session=True)
    logger = subprocess.Popen([sys.executable, os.path.join(ROOT, 'fs5000_serial.py')] + serial_args)
    signal.signal(signal.SIGINT, signal.SIG_IGN)   # Ctrl+C lets the logger close its file
    logger.wait()
finally:
    if anchor:
        anchor.terminate()
        anchor.wait()
        subprocess.call(anchor_cmd)
    server.terminate()
    server.wait()
