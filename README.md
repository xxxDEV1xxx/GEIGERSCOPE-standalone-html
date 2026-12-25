# GEIGERSCOPE-standalone-html
# CTW GEIGER SCOPE
### Unified Geiger Radiation Monitoring & Scientific Data Platform

**Copyright © 2026 Christopher T. Williams. All rights reserved.**

CTW Geiger Scope is an integrated scientific monitoring platform combining Geiger radiation detection, live data visualization, structured event recording, and tamper-evident logging.

The platform is designed to capture instrument readings, preserve measurement history, identify changes in recorded data, and provide independently timestamped records through an external timestamp authority.

---

## Core Capabilities

### 1. Live Geiger Monitoring

- Continuous FS-5000 serial instrument communication.
- Live radiation-rate acquisition in µSv/h.
- Counts-per-second (CPS) and counts-per-minute (CPM) reporting.
- Real-time measurement display.
- Automated instrument detection.
- Session-based measurement logging.

### 2. CTW Geiger Scope Live Interface

The integrated web interface provides a real-time monitoring environment.

- Live Geiger measurement visualization.
- WebSocket-based data broadcasting.
- HTTP dashboard delivery.
- Unified Geiger and SDR data presentation.
- Simultaneous monitoring of available instrument data streams.

**Dashboard:** `http://192.168.1.109:8088/`

**WebSocket:** `ws://192.168.1.109:8765`

### 3. Tamper-Evident Forensic Logging

CTW Geiger Scope incorporates a cryptographic integrity architecture designed to make unauthorized modifications to recorded measurement data detectable.

The integrity system includes:

- SHA-256 record hashing.
- Sequential hash chaining between measurement records.
- Previous-record hash references.
- Cryptographic log-integrity verification.
- Timestamped log manifests.
- Manifest-to-manifest hash chaining.
- External timestamp requests through FreeTSA.
- Software-file fingerprints recorded in manifests.
- Historical integrity verification.

Each chained measurement record incorporates the preceding record's hash. This creates a verifiable sequence in which modification or removal of previously chained records produces an integrity-check failure.

### 4. Independent Timestamp Anchoring

The anchoring subsystem generates SHA-256 fingerprints of available measurement logs and software files.

Manifest records include:

- UTC creation time.
- File names and relative paths.
- File sizes.
- SHA-256 file digests.
- Previous manifest fingerprint.
- System clock information.
- Software fingerprints.

The manifest is submitted to an external timestamp authority using an RFC 3161 timestamp request.

Successful timestamp responses provide independent evidence that the submitted manifest existed in its recorded cryptographic form by the timestamp authority's issuance time.

Anchoring runs automatically at configured intervals when enabled.

Default interval: 600 seconds.

### 5. Integrity Verification

The verification subsystem checks:

- Manifest-chain continuity.
- Recorded file sizes.
- SHA-256 file fingerprints.
- Historical file integrity.
- Serial-record hash-chain continuity.
- External timestamp validity.

Verification identifies missing files, modified records, broken hash chains, and invalid or unavailable timestamp evidence.

### 6. Data Preservation

The system maintains structured measurement records and cryptographic manifests.

Recommended preservation practices include:

- Retaining original measurement files.
- Maintaining separate archival copies.
- Preserving timestamp response files.
- Periodically exporting anchor manifests.
- Recording software versions and modifications.
- Maintaining SHA-256 checksums of archival packages.

---

## System Architecture

| Component | Function |
|---|---|
| `fs5000_serial.py` | Geiger instrument acquisition and serial logging |
| `geiger_live_server.py` | HTTP and WebSocket services |
| `geiger_web.html` | Live monitoring interface |
| `run.py` | Unified application supervisor |
| `anchor.py` | Cryptographic manifests and timestamp verification |
| `data/` | Measurement records and runtime data |
| `data/anchors/` | Integrity manifests and timestamp artifacts |

## Starting the System

From the project directory:

```bash
cd /data/sda4/geiger-portable
.venv/bin/python -u run.py --web-host 0.0.0.0 --web-port 8088
```

The unified launcher starts the live server, serial acquisition process, and configured integrity-anchoring process.

Open the dashboard:

`http://192.168.1.109:8088/`

## Integrity Verification

Verify the available manifests and recorded measurement files:

```bash
python3 anchor.py --verify --cafile cacert.pem --untrusted tsa.crt
```

Generate a new timestamped manifest:

```bash
python3 anchor.py
```

Run periodic anchoring:

```bash
python3 anchor.py --every 600
```

Preserve the complete `data/anchors/` directory, including manifest and timestamp response files.

---

## Scientific Data Integrity

CTW Geiger Scope combines instrument acquisition with cryptographic data-integrity mechanisms.

Its tamper-evident architecture provides a means of detecting changes to previously recorded and anchored information. Hash chaining establishes relationships between sequential records, while external timestamping provides an independently verifiable time reference for submitted manifests.

Cryptographic integrity establishes whether recorded information has remained consistent with its original fingerprint. It does not independently establish the physical accuracy of a measurement or the authenticity of the original instrument input.

## Compatibility
can support five device families. Each reports data differently:

Choice	CPS	CPM	µSv/h	Time
FS-5000 stock	from device	from device	from device	host clock
GQ GMC	from device	last 60 s of CPS	device calibration points	host clock
Rad Pro firmware	pulse count difference	device rate	rate ÷ tube sensitivity	host clock, device time also saved
MightyOhm	from device	from device	from device	host clock
RadiaCode	count rate, rounded	count rate × 60	dose rate × 10,000	host clock
GQ GMC: newer models return 4 bytes for CPS where older ones return 2, and the driver detects which. Calibration is stored on the counter as three points. gqelectronicsllc github
Rad Pro is replacement firmware for several counters, including the FS-5000. It uses 115200 baud text commands, with sensitivity in cpm per µSv/h. github
MightyOhm sends CSV lines with CPS, CPM, uSv/hr and a mode. github
RadiaCode connects through the cdump Python library, and its dose rate needs the ×10,000 conversion. github registry.platformio.org

## License

CTW Geiger Scope is distributed under the **CTW Geiger Scope Scientific Use License, Version 1.0**.

Permitted use is limited to noncommercial scientific research, education, and personal study, subject to the complete license terms.

Commercial use requires prior written consent signed by the Licensor.

The software is research software and is not certified for radiation protection, medical, regulatory, or safety applications. Users are responsible for appropriate calibration and validation.

See `LICENSE.txt` for the complete license.

**Requests for written consent:**  
https://github.com/xxxDEV1xxx

---

**CTW Geiger Scope**  
Christopher T. Williams  
Copyright © 2026. All rights reserved.
