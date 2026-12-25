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

# --- master CPS signature ledger ---
import hashlib as _sm_hash, html as _sm_html, json as _sm_json, os as _sm_os
from datetime import datetime as _sm_dt, timezone as _sm_tz
from fastapi import Request as _SmRequest
from fastapi.responses import HTMLResponse as _SmHTML

_SM_DIR = DATA_DIR + "/sig_master"
_SM_FILE = _SM_DIR + "/master.jsonl"
_SM_START = _SM_DIR + "/started.txt"
_sm_seen = None

def _sm_rows():
    rows = []
    if _sm_os.path.exists(_SM_FILE):
        with open(_SM_FILE, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    rows.append(_sm_json.loads(line))
                except ValueError:
                    pass
    return rows

def _sm_key(e):
    return _sm_hash.sha256(_sm_json.dumps(e, sort_keys=True).encode()).hexdigest()

def _sm_started():
    if _sm_os.path.exists(_SM_START):
        with open(_SM_START) as f:
            return f.read().strip()
    return ""

_SM_LOG = _SM_DIR + "/timelog.jsonl"

def _sm_digest(rec):
    return _sm_hash.sha256(_sm_json.dumps(rec, sort_keys=True).encode()).hexdigest()

def _sm_log_rows():
    if not _sm_os.path.exists(_SM_LOG):
        return []
    with open(_SM_LOG) as f:
        return [_sm_json.loads(x) for x in f if x.strip()]

def _sm_timelog(entries):
    rows = _sm_log_rows()
    seq, prev = (rows[-1]["seq"], rows[-1]["hash"]) if rows else (0, "0" * 64)
    events = []
    if not rows:
        try:
            import subprocess
            ntp = subprocess.run(["timedatectl", "show", "-p", "NTPSynchronized", "--value"],
                                 capture_output=True, text=True, timeout=5).stdout.strip() or "unknown"
        except Exception:
            ntp = "unknown"
        events.append({"event": "LOG_START", "ntp_synchronized": ntp})
    for e in entries:
        ts = e.get("ts")
        events.append({"event": "SIGNATURE", "n": e.get("n"), "sig_sha256": _sm_key(e),
                       "device_ts_ms": ts, "browser_recorded_ms": e.get("rec"), "ts_source": e.get("tsSrc", "signature")})
    if not events:
        return
    with open(_SM_LOG, "a") as f:
        for ev in events:
            now = _sm_dt.now(_sm_tz.utc)
            seq += 1
            ev.update(seq=seq, server_utc=now.isoformat(), server_ms=int(now.timestamp() * 1000), prev=prev)
            if isinstance(ev.get("device_ts_ms"), (int, float)):
                ev["server_minus_device_ms"] = int(ev["server_ms"] - ev["device_ts_ms"])
            prev = ev["hash"] = _sm_digest(ev)
            f.write(_sm_json.dumps(ev) + "\n")
        f.flush()
        _sm_os.fsync(f.fileno())

@app.get("/api/sigmaster/last")
async def _sm_last():
    import re
    return {"n": max((int(x) for e in _sm_rows() for x in re.findall("[0-9]+", str(e.get("n", "")))), default=0)}
@app.get("/api/sigmaster/verify")
async def _sm_verify():
    prev, logged, bad = "0" * 64, set(), []
    rows = _sm_log_rows()
    for i, r in enumerate(rows, 1):
        body = {k: v for k, v in r.items() if k != "hash"}
        if r.get("seq") != i or r.get("prev") != prev or r.get("hash") != _sm_digest(body):
            bad.append(i)
        prev = r.get("hash")
        logged.add(r.get("sig_sha256"))
    master = {_sm_key(e) for e in _sm_rows()}
    signed = logged - {None}
    return {"chain_ok": not bad, "bad_records": bad[:20], "log_records": len(rows), "head_hash": prev,
            "ledger_rows": len(master), "rows_not_in_log": len(master - signed),
            "logged_but_missing": len(signed - master), "started": _sm_started(),
            "ntp_at_start": rows[0].get("ntp_synchronized") if rows else None}

@app.get("/api/sigmaster/timelog")
async def _sm_timelog_file():
    from fastapi.responses import PlainTextResponse
    text = "".join(_sm_json.dumps(r) + "\n" for r in _sm_log_rows())
    return PlainTextResponse(text, headers={"Content-Disposition": 'attachment; filename="timelog.jsonl"'})

@app.post("/api/sigmaster/add")
async def _sm_add(request: _SmRequest):
    global _sm_seen
    body = await request.json()
    if _sm_seen is None:
        _sm_seen = {_sm_key(e) for e in _sm_rows()}
    now = _sm_dt.now(_sm_tz.utc).isoformat()
    old = _sm_started()
    first = old or now
    if first != old:
        with open(_SM_START, "w") as f:
            f.write(first)
    new = {}
    for e in body.get("entries", []):
        if isinstance(e, dict) and e.get("rec") and _sm_key(e) not in _sm_seen:
            new[_sm_key(e)] = e
    if new:
        with open(_SM_FILE, "a+b") as f:
            if f.seek(0, 2):
                f.seek(-1, 2)
                if f.read(1) != b"\n":
                    f.write(b"\n")
            f.write("".join(_sm_json.dumps(e) + "\n" for e in new.values()).encode())
            f.flush()
            _sm_os.fsync(f.fileno())
        _sm_seen.update(new)
    _sm_timelog(new.values())
    return {"added": len(new)}

def _sm_date(e):
    if e.get("d"):
        return e["d"]
    ts = e.get("ts")
    if not isinstance(ts, (int, float)) or not ts:
        return ""
    utc = _sm_dt.fromtimestamp(ts / 1000, _sm_tz.utc)
    if utc.strftime("%H:%M") in str(e.get("t")):
        return utc.strftime("%Y-%m-%d")
    from zoneinfo import ZoneInfo
    return utc.astimezone(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d")
_SM_SORT_BUTTONS = ('<p><button onclick="sortSigs(\'time\')">SORT TIME</button> '
                    '<button onclick="sortSigs(\'value\')">SORT VALUE</button></p>')
_SM_SORT_JS = """<script>
function sortSigs(mode){
  const list=document.getElementById('list');
  const d=r=>r.dataset;
  const rows=Array.from(list.children);
  rows.sort((a,b)=>{
    if(mode==='time') return (d(b).ts-d(a).ts) || (d(b).i-d(a).i);
    if(d(a).seq<d(b).seq) return -1;
    if(d(a).seq>d(b).seq) return 1;
    return d(b).peak-d(a).peak;
  });
  rows.forEach(r=>list.appendChild(r));
}
</script>"""

_SM_SEL = r"""<style id="tlcss">
#list>div{cursor:pointer;user-select:none}
#list>div.sel{background:#123a6b}
#win{position:fixed;top:60px;left:40px;width:80vw;height:70vh;min-width:280px;min-height:160px;display:none;flex-direction:column;background:#080808;border:1px solid #4488FF;resize:both;overflow:hidden}
#bar{cursor:move;background:#14233f;padding:6px;display:flex;gap:8px;align-items:center;touch-action:none;user-select:none}
#tl{overflow:auto;padding:8px;flex:1}
.gap{color:#00FFFF;margin-top:8px}
*{-webkit-print-color-adjust:exact;print-color-adjust:exact}
@media print{
body.tl-open{background:#fff!important;color:#000!important}
body.tl-open>*:not(#win){display:none!important}
body.tl-open #win{display:block!important;position:static;width:auto;height:auto;border:0;background:#fff;overflow:visible}
body.tl-open #bar{display:none}
body.tl-open #tl{overflow:visible}
body.tl-open .gap{color:#000}
}
</style>
<script>
(function(){
const list=document.getElementById('list');
let anchor=null;
list.addEventListener('click',e=>{
  const r=e.target.closest('#list>div');
  if(!r) return;
  const rows=Array.from(list.children), ctrl=e.ctrlKey||e.metaKey;
  if(e.shiftKey && anchor){
    const a=rows.indexOf(anchor), b=rows.indexOf(r);
    const on=ctrl ? anchor.classList.contains('sel') : true;
    if(!ctrl) rows.forEach(x=>x.classList.remove('sel'));
    rows.slice(Math.min(a,b),Math.max(a,b)+1).forEach(x=>x.classList.toggle('sel',on));
    return;
  }
  if(ctrl) r.classList.toggle('sel');
  else { rows.forEach(x=>x.classList.remove('sel')); r.classList.add('sel'); }
  anchor=r;
});
document.body.insertAdjacentHTML('beforeend',
  '<div id="win"><div id="bar"><b style="flex:1">Selected signature timeline</b><button id="tlprint">PRINT</button><button id="tlsave">DOWNLOAD</button><button id="tlclose">CLOSE</button></div><div id="tl"></div></div>');
const $=id=>document.getElementById(id), win=$('win'), tl=$('tl');

function when(r){
  const ts=Number(r.dataset.ts);
  if(ts) return {ms:Math.round(ts),approx:false};
  const t=/(\d{1,2}):(\d\d):(\d\d)\s*([AP]M)?/i.exec(r.dataset.t);
  const d=/^(\d{4})-(\d\d)-(\d\d)$/.exec(r.dataset.d);
  if(!t||!d) return null;
  let h=Number(t[1]);
  if(t[4]) h=h%12+(t[4].toUpperCase()==='PM'?12:0);
  return {ms:new Date(+d[1],d[2]-1,+d[3],h,+t[2],+t[3]).getTime(),approx:true};
}
function dur(ms){
  const p=(v,n)=>String(v).padStart(n||2,'0'), days=Math.floor(ms/864e5);
  return (days?days+'d ':'')+p(Math.floor(ms/36e5)%24)+':'+p(Math.floor(ms/6e4)%60)+':'+p(Math.floor(ms/1000)%60)+'.'+p(ms%1000,3);
}
function line(text){
  const el=document.createElement('div');
  el.className='gap';
  el.textContent=text;
  tl.appendChild(el);
}
function build(){
  const items=Array.from(list.querySelectorAll('.sel')).map(r=>({r:r,w:when(r)}));
  if(!items.length){ alert('Select signatures first.'); return; }
  const known=items.filter(x=>x.w).sort((a,b)=>a.w.ms-b.w.ms || a.r.dataset.i-b.r.dataset.i);
  const unknown=items.filter(x=>!x.w);
  tl.textContent='';
  let head='Selected: '+items.length;
  if(known.length>1) head+=' | first to last: '+dur(known[known.length-1].w.ms-known[0].w.ms);
  line(head+' | ~ means whole-second time');
  known.concat(unknown).forEach((x,n)=>{
    let text=(n+1)+'. ';
    if(!x.w) text+='no usable date/time, not placed in order';
    else {
      const prev=n ? known[n-1].w : null;
      if(prev){
        const gap=x.w.ms-prev.ms, a=(x.w.approx||prev.approx)?'~':'';
        text+='from previous: '+a+dur(gap)+' ('+a+(gap/1000).toFixed(3)+' s)';
      } else text+='first (earliest)';
      text+=' | epoch '+(x.w.ms/1000).toFixed(3);
    }
    line(text);
    const copy=x.r.cloneNode(true);
    copy.classList.remove('sel');
    tl.appendChild(copy);
  });
  win.style.display='flex';
  document.body.classList.add('tl-open');
}
const tools=list.previousElementSibling;
[['TIMELINE SELECTED',build],['CLEAR SELECTION',()=>Array.from(list.children).forEach(x=>x.classList.remove('sel'))]].forEach(([label,fn])=>{
  const b=document.createElement('button');
  b.textContent=label;
  b.onclick=fn;
  tools.append(' ',b);
});
$('tlclose').onclick=()=>{ win.style.display='none'; document.body.classList.remove('tl-open'); };
$('tlprint').onclick=()=>window.print();
$('tlsave').onclick=()=>{
  const page='<!doctype html><meta charset="utf-8"><style>'+$('tlcss').textContent+'</style>'+
    '<body style="background:#080808;color:#aaa;font:12px Consolas,monospace;overflow-wrap:anywhere">'+tl.innerHTML;
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([page],{type:'text/html'}));
  a.download='signature_timeline_'+new Date().toISOString().replace(/[:.]/g,'_').slice(0,19)+'.html';
  a.click();
};
let drag=null;
const bar=$('bar');
bar.addEventListener('pointerdown',e=>{
  if(e.target.tagName==='BUTTON') return;
  drag={x:e.clientX-win.offsetLeft, y:e.clientY-win.offsetTop};
  bar.setPointerCapture(e.pointerId);
});
bar.addEventListener('pointermove',e=>{
  if(!drag) return;
  win.style.left=(e.clientX-drag.x)+'px';
  win.style.top=Math.max(0,e.clientY-drag.y)+'px';
});
bar.addEventListener('pointerup',()=>{ drag=null; });
})();
</script>"""

@app.get("/api/sigmaster")
async def _sm_download():
    esc = lambda v: _sm_html.escape(str("" if v is None else v).replace("\u00e2\u20ac\u201c", "-"))
    out = []
    for e in _sm_rows():
        seq = [v if isinstance(v, (int, float)) else 0 for v in e.get("seq") or []]
        top = max(e.get("peak") or 1, 1) if isinstance(e.get("peak"), (int, float)) else max(seq + [1])
        bars = ""
        for v in seq:
            w, h = (4, 2) if v == 0 else (3, max(3, round(v / top * 14)))
            col = "#222" if v == 0 else "#FF4444" if v >= 10 else "#FFAA00" if v >= 4 else "#00FF88"
            bars += f'<i style="display:inline-block;width:{w}px;height:{h}px;background:{col};margin-right:1px"></i>'
        out.append(f'<div data-i="{len(out)}" data-t="{esc(e.get("t"))}" data-d="{esc(_sm_date(e))}" data-ts="{e.get("ts") if isinstance(e.get("ts"), (int, float)) else 0}" data-peak="{top}" data-seq="{",".join(map(str, seq))}" style="border-bottom:1px solid #222;padding:3px 0">#{esc(e.get("n"))} {bars} {esc(e.get("t"))} {esc(_sm_date(e))}'
                   f'<br>CPS [{",".join(map(str, seq))}] peak={esc(e.get("peak"))} points={len(seq)}</div>')
    page = ('<!doctype html><meta charset="utf-8"><body style="background:#080808;color:#aaa;'
            'font:12px Consolas,monospace;overflow-wrap:anywhere"><h3>Master CPS signature ledger</h3>'
            f'<p>Started (UTC): {esc(_sm_started())}<br>Signatures: {len(out)}</p>' + _SM_SORT_BUTTONS + '<div id="list">' + "".join(out) + '</div>' + _SM_SORT_JS + _SM_SEL)
    name = "master_signatures_" + _sm_dt.now(_sm_tz.utc).strftime("%Y-%m-%dT%H_%M_%S") + ".html"
    return _SmHTML(page, headers={"Content-Disposition": f'attachment; filename="{name}"'})
