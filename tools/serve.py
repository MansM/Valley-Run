"""Offers the films, sounds and pictures in renders/ and renders/check game/ to devices in the home network: python tools/serve.py [minutes] [port] [address]
The folders are read again for every page, newest first, so a new render is there by itself. Everything else on the computer stays out of reach: only files that are in the list are sent, only to private addresses, nothing can be uploaded. Stops by itself (480 minutes if nothing is said) or with Ctrl+C. No other packages needed."""
import datetime, html, http.server, ipaddress, mimetypes, os, socket, sys, threading, time, urllib.parse
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'renders'); FOLDERS = ('', 'check game'); KINDS = {'.mp4': 'Film', '.mov': 'Film', '.mkv': 'Film', '.wav': 'Sound', '.jpg': 'Picture', '.png': 'Picture'}
FRESH = 12          # seconds: a file that changed so recently is probably still being written
def files():
    """address in the browser -> path, name, folder, size, time; newest first"""
    L = []
    for d in FOLDERS:
        try: E = list(os.scandir(os.path.join(R, d)))
        except OSError: continue
        for e in E:
            try:
                if e.is_file(follow_symlinks=False) and not e.name.startswith('.') and os.path.splitext(e.name)[1].lower() in KINDS: s = e.stat(); L.append(('/'+urllib.parse.quote('/'.join(filter(None, (d, e.name)))), (e.path, e.name, d, s.st_size, s.st_mtime)))
            except OSError: pass          # has just been deleted or renamed
    return dict(sorted(L, key=lambda q: -q[1][4]))
def page():
    now, day, out = time.time(), None, []
    for url, (_, name, d, size, t) in files().items():
        w = datetime.datetime.fromtimestamp(t); n, kind = os.path.splitext(name); busy = now-t < FRESH
        if w.date() != day: day = w.date(); out.append(f'<h2>{w:%A} {w.day} {w:%B}</h2>')
        out.append(f'<div class="f"><b>{html.escape(n)}</b><small>{KINDS[kind.lower()]}, {size/1048576:.0f} MB, {w:%H:%M}{" &middot; "+html.escape(d) if d else ""}</small>'+('<small>Still being written, back in a moment</small>' if busy else f'<a class="b" href="{url}?save=1">Download</a><a href="{url}">Open here</a>')+'</div>')
    return ('<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="30"><title>Valley Run files</title><style>body{margin:0 auto;max-width:760px;background:#0c1f22;color:#edf1ea;font:17px/1.45 system-ui,sans-serif;padding:24px 18px 60px}h1{margin:0}h2{font-size:16px;margin:30px 0 4px;color:#9fbab6;font-weight:600}.f{padding:14px 0;border-top:1px solid #24413f}b{display:block;overflow-wrap:anywhere}small{display:block;color:#9fbab6;margin:2px 0 8px}a{color:#4fc3b8;display:inline-block;padding:10px 16px 10px 0}.b{background:#4fc3b8;color:#06201f;padding:10px 20px;margin-right:16px;text-decoration:none;font-weight:600;border-radius:4px}</style><h1>Valley Run</h1>'+(''.join(out) or '<p>No films yet. A new render shows up here by itself.</p>')+'</html>').encode()
class Files(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'; server_version = 'files'; sys_version = ''; timeout = 120
    def do_HEAD(s): s.answer(False)
    def do_GET(s): s.answer(True)
    def answer(s, body):
        if not ipaddress.ip_address(s.client_address[0]).is_private: return s.send_error(403)          # only from the home network
        u = urllib.parse.urlsplit(s.path)
        if u.path == '/': p = page(); s.send_response(200); s.send_header('Content-Type', 'text/html; charset=utf-8'); s.send_header('Cache-Control', 'no-store'); s.send_header('Content-Length', str(len(p))); s.end_headers(); body and s.wfile.write(p); return
        q = files().get('/'+urllib.parse.quote(urllib.parse.unquote(u.path[1:])))
        if not q: return s.send_error(404)
        try: f = open(q[0], 'rb')
        except OSError: return s.send_error(404)
        with f:
            size = os.fstat(f.fileno()).st_size; a, b, part = 0, size-1, False; r = s.headers.get('Range', '')          # players ask for pieces of a film
            if r.startswith('bytes=') and ',' not in r:
                x, _, y = r[6:].partition('-')
                try: a, b = (int(x), min(int(y), size-1) if y else size-1) if x else (max(0, size-int(y)), size-1); part = True
                except ValueError: pass
                if part and not 0 <= a <= b: s.send_response(416); s.send_header('Content-Range', f'bytes */{size}'); s.send_header('Content-Length', '0'); s.end_headers(); return
            s.send_response(206 if part else 200); s.send_header('Content-Type', mimetypes.guess_type(q[1])[0] or 'application/octet-stream'); s.send_header('Accept-Ranges', 'bytes'); s.send_header('Content-Length', str(b-a+1))
            if part: s.send_header('Content-Range', f'bytes {a}-{b}/{size}')
            if 'save' in u.query: s.send_header('Content-Disposition', "attachment; filename*=UTF-8''"+urllib.parse.quote(q[1]))
            s.end_headers()
            if not body: return
            left = b-a+1; f.seek(a)
            try:
                while left > 0 and (d := f.read(min(1 << 20, left))): s.wfile.write(d); left -= len(d)
            except (ConnectionError, TimeoutError): s.close_connection = True
            if left > 0: s.close_connection = True
        if a == 0 and b == size-1 and left == 0: print(time.strftime('%H:%M:%S'), s.client_address[0], q[1], 'complete', flush=True)
    def log_message(s, f, *a): pass
def home():
    """the address of this computer in the home network; nothing is sent for this"""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s: s.connect(('10.255.255.255', 1)); a = s.getsockname()[0]
    if not ipaddress.ip_address(a).is_private: sys.exit(f'{a} is not an address of a home network. Name one: python tools/serve.py 480 8000 <address>')
    return a
if __name__ == '__main__':
    A = sys.argv[1:]; minutes = float(A[0]) if A else 480; port = int(A[1]) if len(A) > 1 else 8000; host = A[2] if len(A) > 2 else home()
    h = http.server.ThreadingHTTPServer((host, port), Files); h.daemon_threads = True; h.handle_error = lambda *a: None; t = threading.Timer(minutes*60, h.shutdown); t.daemon = True; t.start(); print(f'http://{host}:{port}/   for {minutes:.0f} minutes, Ctrl+C stops it', flush=True)
    try: h.serve_forever()
    except KeyboardInterrupt: pass
    print('stopped', flush=True)
