import argparse
import json
import os
import sys
from pathlib import Path

import requests

CONF_DIR = Path.home() / ".config" / "dg"
CONF = CONF_DIR / "config.json"
HIST = CONF_DIR / "history.json"


def load(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def save(path, data):
    CONF_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))
    path.chmod(0o600)


def cfg():
    c = load(CONF, {})
    server = os.environ.get("DG_SERVER") or c.get("server")
    if not server:
        sys.exit("Sunucu ayarlı değil. Önce: dg config --server https://SUNUCU.onrender.com")
    return server.rstrip("/"), os.environ.get("DG_API_KEY") or c.get("key", "")


def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.1f} {u}" if u != "B" else f"{n} B"
        n /= 1024


def bar(done, total):
    pct = done * 100 // total if total else 100
    sys.stderr.write(f"\r  {pct:3d}%  {human(done)} / {human(total)}   ")
    sys.stderr.flush()


def fail(r):
    try:
        msg = r.json().get("detail", r.text)
    except Exception:
        msg = r.text
    sys.exit(f"Hata {r.status_code}: {msg}")


def cmd_config(a):
    c = load(CONF, {})
    if a.server:
        c["server"] = a.server
    if a.key:
        c["key"] = a.key
    save(CONF, c)
    print("Kaydedildi:", CONF)


def cmd_up(a):
    server, key = cfg()
    p = Path(a.file)
    if not p.is_file():
        sys.exit(f"Dosya yok: {p}")
    size = p.stat().st_size

    def gen():
        done = 0
        with p.open("rb") as f:
            while chunk := f.read(1024 * 256):
                done += len(chunk)
                bar(done, size)
                yield chunk

    r = requests.put(f"{server}/upload", params={"name": p.name}, data=gen(),
                     headers={"X-API-Key": key, "Content-Length": str(size)}, timeout=600)
    sys.stderr.write("\n")
    if not r.ok:
        fail(r)
    d = r.json()
    h = load(HIST, {})
    h[d["code"]] = {"name": d["name"], "size": d["size"], "token": d["delete_token"]}
    save(HIST, h)
    print(f"Link : {server}/f/{d['code']}")
    print(f"Kod  : {d['code']}   (indirmek için: dg get {d['code']})")


def cmd_get(a):
    server, _ = cfg()
    code = a.code.rstrip("/").split("/")[-1]
    i = requests.get(f"{server}/info/{code}", timeout=30)
    if not i.ok:
        fail(i)
    info = i.json()
    out = Path(a.output or info["name"])
    with requests.get(f"{server}/f/{code}", stream=True, timeout=600) as r:
        if not r.ok:
            fail(r)
        done = 0
        with out.open("wb") as f:
            for chunk in r.iter_content(1024 * 256):
                f.write(chunk)
                done += len(chunk)
                bar(done, info["size"])
    sys.stderr.write("\n")
    print("Kaydedildi:", out)


def cmd_info(a):
    server, _ = cfg()
    r = requests.get(f"{server}/info/{a.code}", timeout=30)
    if not r.ok:
        fail(r)
    d = r.json()
    print(f"{d['name']}  {human(d['size'])}  {d['created_at']}")


def cmd_ls(a):
    server, _ = cfg()
    h = load(HIST, {})
    if not h:
        print("Henüz yüklediğin dosya yok.")
    for code, d in h.items():
        print(f"{code}  {human(d['size']):>10}  {d['name']}  {server}/f/{code}")


def cmd_rm(a):
    server, _ = cfg()
    h = load(HIST, {})
    token = a.token or h.get(a.code, {}).get("token")
    if not token:
        sys.exit("Silme anahtarı yok. Şöyle ver: dg rm KOD ANAHTAR")
    r = requests.delete(f"{server}/f/{a.code}", params={"token": token}, timeout=30)
    if not r.ok:
        fail(r)
    h.pop(a.code, None)
    save(HIST, h)
    print("Silindi:", a.code)


def main():
    ap = argparse.ArgumentParser(prog="dg", description="Terminalden dosya paylaş")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("config", help="sunucu/anahtar ayarla")
    p.add_argument("--server")
    p.add_argument("--key")
    p.set_defaults(fn=cmd_config)

    p = sub.add_parser("up", help="dosya yükle")
    p.add_argument("file")
    p.set_defaults(fn=cmd_up)

    p = sub.add_parser("get", help="dosya indir")
    p.add_argument("code")
    p.add_argument("-o", "--output")
    p.set_defaults(fn=cmd_get)

    p = sub.add_parser("info", help="dosya bilgisi")
    p.add_argument("code")
    p.set_defaults(fn=cmd_info)

    p = sub.add_parser("ls", help="yüklediklerini listele")
    p.set_defaults(fn=cmd_ls)

    p = sub.add_parser("rm", help="dosya sil")
    p.add_argument("code")
    p.add_argument("token", nargs="?")
    p.set_defaults(fn=cmd_rm)

    a = ap.parse_args()
    try:
        a.fn(a)
    except requests.RequestException as e:
        sys.exit(f"Bağlantı hatası: {e}")
    except KeyboardInterrupt:
        sys.exit("\nİptal edildi")


if __name__ == "__main__":
    main()
