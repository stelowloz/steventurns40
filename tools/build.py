#!/usr/bin/env python3
"""Build the locked site.

  SITE_PASSWORD=... python3 tools/build.py SOURCE.html REPO_DIR [--plain FILE] [--new-salt]
  SITE_PASSWORD=... python3 tools/build.py --unlock REPO_DIR/index.html > SOURCE.html

SOURCE.html is the readable page (title, font link, style, markup and script in one file,
no doctype). The build wraps it into a full page, encrypts that with a key made from the
password, and writes REPO_DIR/index.html and REPO_DIR/404.html: a lock screen that
decrypts the page in the browser. Nothing readable and no password is written to REPO_DIR.
"""
import base64, hashlib, json, os, re, sys, unicodedata
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ITER = 600000
DESC = ("Steven's 40th birthday trip across Asia, May 28 to June 24, 2027. See the day-by-day plan, "
        "pick a leg to join, and find where to stay and what to book.")
SHARE = "https://steventurns40.com/img/share.jpg?v=4"
ALT = ("Steven Turns 40, in big sunset-colored numbers on a dark background with gold stars. "
       "May 28 to June 24, 2027, Tokyo to Singapore.")
ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cdefs%3E"
        "%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0' stop-color='%23B5174B'/%3E"
        "%3Cstop offset='1' stop-color='%23F59E1B'/%3E%3C/linearGradient%3E%3C/defs%3E"
        "%3Ccircle cx='16' cy='16' r='15' fill='url(%23g)'/%3E%3C/svg%3E")
CLAUDE_META = '<meta name="claude:viewport-fit-sides" content="cover">\n'
SPLIT = '<header class="top">'
H0, H1, B0, B1 = '<!--source:head-->', '<!--/source:head-->', '<!--source:body-->', '<!--/source:body-->'

META = '''<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="description" content="@@DESC@@">
<meta property="og:type" content="website">
<meta property="og:title" content="Steven Turns 40">
<meta property="og:description" content="@@DESC@@">
<meta property="og:url" content="https://steventurns40.com/">
<meta property="og:image" content="@@SHARE@@">
<meta property="og:image:width" content="2400">
<meta property="og:image:height" content="1260">
<meta property="og:image:alt" content="@@ALT@@">
<meta name="twitter:image" content="@@SHARE@@">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="@@ICON@@">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'''.replace('@@DESC@@', DESC).replace('@@SHARE@@', SHARE).replace('@@ALT@@', ALT).replace('@@ICON@@', ICON)

PAGE = '''<!doctype html>
<html lang="en">
<head>
@@META@@
<style>:root{color-scheme:light;padding:env(safe-area-inset-top,0px) 0 env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>
@@H0@@
@@HEAD@@
@@H1@@
</head>
<body>
@@B0@@
@@BODY@@
@@B1@@
<script>addEventListener('hashchange',function(){if(location.hash==='#lock'){try{localStorage.removeItem('st40-key')}catch(e){}try{sessionStorage.removeItem('st40-key')}catch(e){}try{history.replaceState(null,'',location.pathname)}catch(e){}location.reload()}})</script>
</body>
</html>
'''

# The lock screen. Keep it free of any hint to the password.
LOCK = '''<!doctype html>
<html lang="en">
<head>
@@META@@
<meta name="robots" content="noindex,nofollow">
<title>Steven Turns 40</title>
<script id="vault" type="application/json">@@VAULT@@</script>
<script>
(function(){
  var V=JSON.parse(document.getElementById('vault').textContent),K='st40-key';
  var $=function(id){return document.getElementById(id)};
  function store(n){try{return window[n]}catch(e){return null}}
  var LS=store('localStorage'),SS=store('sessionStorage');
  function get(s){try{return s&&s.getItem(K)}catch(e){return null}}
  function put(s,v){try{s&&s.setItem(K,v)}catch(e){}}
  function del(s){try{s&&s.removeItem(K)}catch(e){}}
  function bytes(b64){var s=atob(b64),u=new Uint8Array(s.length);for(var i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return u}
  function text(buf){var u=new Uint8Array(buf),s='';for(var i=0;i<u.length;i++)s+=String.fromCharCode(u[i]);return btoa(s)}
  function derive(p){return crypto.subtle.importKey('raw',new TextEncoder().encode(p),'PBKDF2',false,['deriveBits']).then(function(k){
    return crypto.subtle.deriveBits({name:'PBKDF2',salt:bytes(V.salt),iterations:V.iter,hash:'SHA-256'},k,256)})}
  function open(raw){return crypto.subtle.importKey('raw',raw,'AES-GCM',false,['decrypt']).then(function(k){
    return crypto.subtle.decrypt({name:'AES-GCM',iv:bytes(V.iv)},k,bytes(V.data))}).then(function(buf){return new TextDecoder().decode(buf)})}
  function ready(fn){if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',fn);else fn()}
  // Replace the page only once this lock screen has finished parsing, or the write is appended to it instead.
  function show(html){ready(function(){setTimeout(function(){document.open();document.write(html);document.close()},0)})}
  function gate(){ready(function(){
    var f=$('f'),pw=$('pw'),see=$('see'),keep=$('keep'),go=$('go'),msg=$('msg');
    see.addEventListener('click',function(){var on=pw.type==='password';pw.type=on?'text':'password';see.textContent=on?'Hide':'Show';see.setAttribute('aria-pressed',on?'true':'false');pw.focus()});
    f.addEventListener('submit',function(e){e.preventDefault();
      var p=pw.value.trim().toLowerCase();if(p.normalize)p=p.normalize('NFKC');
      if(!p){msg.textContent='Type the password first.';pw.focus();return}
      go.disabled=true;go.textContent='Unlocking\\u2026';msg.textContent='';
      derive(p).then(function(bits){return open(bits).then(function(html){var k=text(bits);put(SS,k);if(keep.checked)put(LS,k);show(html)})})
        .catch(function(){go.disabled=false;go.textContent='Unlock';msg.textContent="Not quite. Check Steven's text and try again.";pw.focus();try{pw.select()}catch(e){}})});
    $('gate').hidden=false;try{pw.focus()}catch(e){}})}
  function forget(){del(LS);del(SS)}
  if(!(window.crypto&&crypto.subtle&&window.TextEncoder&&window.TextDecoder)){
    ready(function(){$('f').hidden=true;$('lede').textContent='This browser cannot open the lock. Try the latest Safari or Chrome.';$('gate').hidden=false});return}
  if(location.hash==='#lock'){forget();try{history.replaceState(null,'',location.pathname)}catch(e){}gate();return}
  var saved=get(SS)||get(LS),raw=null;
  if(saved){try{raw=bytes(saved)}catch(e){}}
  if(raw)open(raw).then(show,function(){forget();gate()});else{if(saved)forget();gate()}
})();
</script>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Dela+Gothic+One&family=Figtree:wght@400;500;600;700&family=DM+Mono:wght@400;500&display=swap">
<style>
:root{color-scheme:dark}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{background:#0A0512}
body{margin:0;min-height:100vh;min-height:100dvh;display:flex;align-items:center;justify-content:center;color:#F6EDE0;
  font:400 16px/1.5 'Figtree',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;
  padding:max(28px,env(safe-area-inset-top,0px)) max(16px,env(safe-area-inset-right,0px)) max(28px,env(safe-area-inset-bottom,0px)) max(16px,env(safe-area-inset-left,0px));
  background:radial-gradient(ellipse 80% 46% at 50% 30%,rgba(150,24,84,.22),rgba(10,5,18,0) 78%),linear-gradient(180deg,#0A0512,#140720 55%,#1F0A22)}
.gate{width:100%;max-width:400px;text-align:center}
h1{margin:0;font:400 1rem/1 'Dela Gothic One','Arial Black',Impact,sans-serif}
.who{display:block;font-size:clamp(15px,4.6vw,19px);letter-spacing:.36em;margin-right:-.36em;text-transform:uppercase}
.mark{position:relative;display:block;margin:10px auto 0;max-width:400px}
.mark svg{position:absolute;inset:0;width:100%;height:100%}
.num{position:relative;display:block;font-size:clamp(132px,43vw,176px);line-height:1.12;letter-spacing:-.01em}
.num b{font-weight:400;position:relative;background:linear-gradient(100deg,#C2185B,#E8452F 46%,#F6A823);-webkit-background-clip:text;background-clip:text;color:transparent}
.num i{font-style:normal;position:absolute;left:0;right:0;top:0;color:transparent;-webkit-text-stroke:1.5px rgba(233,198,128,.85);transform:translate(5px,5px)}
.eyebrow{margin:14px 0 0;font:500 12px/1 'DM Mono',ui-monospace,Menlo,Consolas,monospace;letter-spacing:.3em;margin-right:-.3em;text-transform:uppercase;color:#E9C680}
.lede{margin:12px auto 22px;max-width:320px;color:#D9CFE0}
form{text-align:left}
label[for=pw]{display:block;margin:0 0 7px;font:500 11px/1 'DM Mono',ui-monospace,Menlo,Consolas,monospace;letter-spacing:.22em;text-transform:uppercase;color:#E9C680}
.field{position:relative}
#pw{width:100%;padding:14px 76px 14px 15px;border-radius:12px;border:1px solid rgba(233,198,128,.5);background:#1A0F27;color:#F6EDE0;font:500 17px/1.3 'Figtree',system-ui,sans-serif}
#pw:focus-visible,#see:focus-visible,#go:focus-visible,#keep:focus-visible{outline:2px solid #F6A823;outline-offset:2px}
#see{position:absolute;right:6px;top:50%;transform:translateY(-50%);padding:9px 10px;border:0;border-radius:8px;background:none;color:#E9C680;cursor:pointer;font:500 11px/1 'DM Mono',ui-monospace,Menlo,Consolas,monospace;letter-spacing:.16em;text-transform:uppercase}
.keep{display:flex;align-items:center;gap:9px;margin:14px 2px 18px;font-size:15px;color:#D9CFE0;cursor:pointer}
#keep{width:18px;height:18px;margin:0;accent-color:#E8452F}
#go{width:100%;padding:15px;border:0;border-radius:12px;cursor:pointer;color:#fff;background:linear-gradient(100deg,#A3154F,#CF3B30);font:700 17px/1 'Figtree',system-ui,sans-serif}
#go:disabled{opacity:.7;cursor:progress}
#msg{min-height:1.5em;margin:12px 0 0;text-align:center;color:#FFB9AD;font-weight:500}
.fine{margin:10px 0 0;font-size:14px;color:#A99FB5}
</style>
</head>
<body>
<main class="gate" id="gate" hidden>
  <h1><span class="who">Steven Turns</span>
    <span class="mark">
      <svg viewBox="0 0 400 200" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
        <defs>
          <path id="sp" d="M0 -12C.8 -3.5 3.5 -.8 12 0C3.5 .8 .8 3.5 0 12C-.8 3.5 -3.5 .8 -12 0C-3.5 -.8 -.8 -3.5 0 -12Z"/>
        </defs>
        <g fill="#E9C680"><use href="#sp" transform="translate(34 44)"/><use href="#sp" transform="translate(372 132) scale(.85)"/><use href="#sp" transform="translate(356 30) scale(.5)" opacity=".8"/><use href="#sp" transform="translate(22 150) scale(.45)" opacity=".8"/></g>
      </svg>
      <span class="num"><i aria-hidden="true">40</i><b>40</b></span>
    </span>
  </h1>
  <p class="eyebrow">Invitation only</p>
  <p class="lede" id="lede">Got the password from Steven? Type it in and come aboard.</p>
  <form id="f" novalidate>
    <label for="pw">Password</label>
    <div class="field">
      <input id="pw" name="password" type="password" autocomplete="current-password" autocapitalize="none" autocorrect="off" spellcheck="false" autofocus>
      <button type="button" id="see" aria-pressed="false">Show</button>
    </div>
    <label class="keep"><input type="checkbox" id="keep" checked> Remember me on this device</label>
    <button type="submit" id="go">Unlock</button>
    <p id="msg" role="alert"></p>
  </form>
  <p class="fine">No password? Ask Steven for it.</p>
</main>
<noscript><p style="max-width:400px;text-align:center">Steven Turns 40 is invitation only, and this page needs JavaScript to unlock.</p></noscript>
</body>
</html>
'''

def norm(pw):
    return unicodedata.normalize('NFKC', pw.strip().lower())

def key(pw, salt, iters=ITER):
    return hashlib.pbkdf2_hmac('sha256', norm(pw).encode('utf-8'), salt, iters, 32)

def wrap(src):
    i = src.index(SPLIT)
    head, body = src[:i].replace(CLAUDE_META, ''), src[i:]
    return (PAGE.replace('@@META@@', META).replace('@@H0@@', H0).replace('@@H1@@', H1).replace('@@B0@@', B0)
            .replace('@@B1@@', B1).replace('@@HEAD@@', head.strip()).replace('@@BODY@@', body.strip()))

def unwrap(doc):
    head = doc[doc.index(H0) + len(H0):doc.index(H1)].strip()
    body = doc[doc.index(B0) + len(B0):doc.index(B1)].strip()
    head = head.replace('</title>\n', '</title>\n' + CLAUDE_META, 1)
    return head + '\n\n' + body + '\n'

def vault_of(html):
    m = re.search(r'<script id="vault" type="application/json">(.*?)</script>', html, re.S)
    return json.loads(m.group(1)) if m else None

def lock(doc, pw, salt):
    iv = os.urandom(12)
    data = AESGCM(key(pw, salt)).encrypt(iv, doc.encode('utf-8'), None)
    b = lambda x: base64.b64encode(x).decode('ascii')
    v = json.dumps({'v': 1, 'iter': ITER, 'salt': b(salt), 'iv': b(iv), 'data': b(data)}, separators=(',', ':'))
    return LOCK.replace('@@META@@', META).replace('@@VAULT@@', v)

def unlock(html, pw):
    v = vault_of(html)
    d = base64.b64decode
    return AESGCM(key(pw, d(v['salt']), v['iter'])).decrypt(d(v['iv']), d(v['data']), None).decode('utf-8')

def main(a):
    pw = os.environ.get('SITE_PASSWORD', '')
    if len(norm(pw)) < 8:
        sys.exit('Set SITE_PASSWORD (8 characters or more). It is never written to disk.')
    if a and a[0] == '--unlock':
        sys.stdout.write(unwrap(unlock(open(a[1], encoding='utf-8').read(), pw)))
        return
    flags = [x for x in a if x.startswith('--')]
    pos = [x for x in a if not x.startswith('--')]
    plain = None
    if '--plain' in a:
        plain = a[a.index('--plain') + 1]; pos.remove(plain)
    src_path, repo = pos[0], pos[1]
    src = open(src_path, encoding='utf-8').read()
    assert '—' not in src, 'em dash found in the source'
    doc = wrap(src)
    squash = lambda t: re.sub(r'\s+', ' ', t).strip()
    assert squash(unwrap(doc)) == squash(src), 'wrap/unwrap does not round-trip'
    old = os.path.join(repo, 'index.html')
    v = vault_of(open(old, encoding='utf-8').read()) if os.path.exists(old) else None
    salt = base64.b64decode(v['salt']) if v and '--new-salt' not in flags else os.urandom(16)
    out = lock(doc, pw, salt)
    assert unlock(out, pw) == doc
    for name in ('index.html', '404.html'):
        open(os.path.join(repo, name), 'w', encoding='utf-8').write(out)
    if plain:
        open(plain, 'w', encoding='utf-8').write(doc)
    print('locked site built: %d bytes, page inside %d bytes, salt %s' % (len(out), len(doc), 'kept' if v and '--new-salt' not in flags else 'new'))

if __name__ == '__main__':
    main(sys.argv[1:])
