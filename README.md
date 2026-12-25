# GEIGERSCOPE-standalone-html
```text
CTW GEIGER SCOPE SCIENTIFIC USE LICENSE, Version 1.0
Copyright (c) 2026 Christopher T. Williams. All rights reserved.

1. SCOPE. "Software" means the source code, pages, scripts and documentation
in this package that the copyright holder owns. "Licensor" means Christopher
T. Williams. Third-party libraries, fonts, sounds and images are excluded and
remain under their owners' terms.

2. ACCEPTANCE. Using, copying, modifying or distributing the Software means
you accept this License. Without acceptance you have no right to do so.

3. PERMITTED USE. Licensor grants you a limited, non-exclusive, royalty-free,
non-transferable, revocable license to use, copy and modify the Software
solely for noncommercial scientific research, education and personal study.

4. COMMERCIAL USE PROHIBITED. No commercial use is permitted without the
Licensor's prior written consent, signed by the Licensor. Commercial use
includes selling, renting, sublicensing or hosting the Software for a fee;
including it in a product or paid service; using it in paid consulting,
testing, monitoring or investigation; and any use by or for a for-profit
organization in the course of its business.

5. REDISTRIBUTION. You may share copies, modified or not, only free of
charge, only under this License, and only if every copy keeps this full
License text, all copyright notices and the file headers. You may not remove,
alter or relicense them.

6. MODIFICATIONS. Modified files must state prominently who changed them,
when, and what was changed. Modified versions must not be presented as the
original or as endorsed by the Licensor.

7. ATTRIBUTION. Publications, presentations, datasets and reports that rely
on the Software must credit "CTW Geiger Scope, Christopher T. Williams" and
state the version used and any modifications. Your own measurement data and
results remain yours.

8. RESERVATION OF RIGHTS. All rights not expressly granted are reserved. No
trademark license is granted, and no patent license is granted by
implication, estoppel or otherwise.

9. NOT A CERTIFIED INSTRUMENT. The Software is research software. It is not
certified for radiation protection, safety, medical, regulatory or
evidentiary use. Do not rely on it to protect life, health or property. You
are responsible for calibration and for validating all results.

10. NO WARRANTY. THE SOFTWARE IS PROVIDED "AS IS" AND "AS AVAILABLE",
WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE, ACCURACY AND NONINFRINGEMENT.

11. LIMITATION OF LIABILITY. TO THE MAXIMUM EXTENT PERMITTED BY LAW, THE
LICENSOR IS NOT LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
CONSEQUENTIAL OR PUNITIVE DAMAGES, OR FOR LOSS OF DATA, PROFIT OR USE,
ARISING FROM THE SOFTWARE OR THIS LICENSE, UNDER ANY THEORY.

12. TERMINATION. Your rights end automatically if you breach this License.
You must then stop using the Software and destroy your copies. Sections 4 and
8 through 14 survive termination.

13. ENFORCEMENT AND LAW. Breach may cause irreparable harm, and the Licensor
may seek injunctive relief in addition to other remedies. California law
governs, without regard to conflict of law rules. Where jurisdiction allows,
disputes are heard in the state or federal courts serving Riverside County,
California.

14. GENERAL. If any provision is unenforceable, the rest remains in effect.
Failure to enforce a provision does not waive it. This is the entire license
for the Software.

Requests for written consent: https://github.com/xxxDEV1xxx
```

# CTW Geiger Scope

A browser-based Geiger counter scope, logger and signature ledger.
Inventor: Christopher T. Williams

## Quick start
1. Install Python 3.9 or newer.
2. Plug in the counter.
3. Run `python3 run.py` (Windows: `python run.py`).
4. Enter location and notes, or leave them blank, then press Enter to start.
5. Open http://127.0.0.1:8088/ in a browser.

The first run needs internet access to install dependencies. Press Ctrl+C to stop.
Pressing Enter while logging opens the annotation menu; logging continues.

## Options
| Option | Purpose |
| --- | --- |
| `--web-host IP` | Let other machines on your network view the scope |
| `--web-port N` | Web port (default 8088) |
| `--port NAME` | Serial port, such as COM4 or /dev/ttyUSB0 |
| `--device NAME` | fs5000, gmc, radpro, mightyohm or radiacode |
| `--baud N` | Override the serial speed |
| `--cpm-per-usv N` | Override tube sensitivity (gmc and radpro) |

The data feed uses port 8765. There is no login, so only expose it on a trusted network.

## Supported counters
The Bosean FS-5000 (stock firmware) is detected automatically and is the only
device the author's setup has been seen reading. GQ GMC, Rad Pro, MightyOhm and
RadiaCode drivers are written from published protocols and are untested on
hardware. RadiaCode needs `pip install radiacode`.

## Capabilities
- Live dose rate, CPS, CPM and dose display with audible alarms.
- Panorama view with a 1 to 60 minute span, drag to scroll and click to zoom.
- History held on screen: up to one hour of samples.
- CPS signature capture: a signature starts at the first nonzero reading and ends
  after 4 zero readings in a row. Each records its start and end time.
- Master ledger on disk that continues numbering across restarts.
- Export as HTML: sort by time or value, select rows (click, Ctrl, Shift), and
  build a movable, printable timeline with the gap between each signature.
- Hash-chained time log. Check it at /api/sigmaster/verify and download it at
  /api/sigmaster/timelog.
- Raw session logs as compressed JSON lines with nanosecond timestamp fields.

## Getting good results
- Keep the computer clock synchronized before logging.
- Keep one browser tab open on the scope. Signatures are recorded only while it
  is open, and two tabs can create duplicates or repeated numbers.
- Record a long background run at each location before judging any pattern.
- Note location, placement and nearby sources in the annotation.
- Keep original logs unchanged and work on copies.
- Record the verify endpoint's head_hash somewhere off the machine.

## Limits
- This is research software, not a certified instrument.
- Random background counts also form signatures, including repeating patterns.
- Timestamps are taken when the computer receives data, not at the tube.
  Nanosecond fields are not nanosecond accuracy.
- A hash chain reveals casual edits but can be rebuilt by someone with full
  access. It does not by itself establish forensic or legal validity.
- Different tubes and detectors are not directly comparable.
- On-screen threshold labels start SPIKE at 0.20 uSv/h; the server event
  detector uses 0.27 uSv/h.
- Saving source reference signatures needs an account system that is not included.
- Sounds in this release are replacement tones.
