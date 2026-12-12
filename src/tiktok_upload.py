"""Sube el vídeo a TikTok con la API oficial (Content Posting API). Es gratuita.

Necesita estos secretos en GitHub (Settings → Secrets → Actions):
  TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN
Si no están, el paso se salta sin error.

Modos (config.json -> tiktok.mode):
  "inbox"  → el vídeo llega a tu bandeja de TikTok (notificación) y lo publicas con 2 toques.
  "direct" → publicación directa. Mientras TikTok no audite tu app, solo permite
             publicar en privado (SELF_ONLY).
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://open.tiktokapis.com"


def _req(method, url, data=None, headers=None, form=False):
    headers = dict(headers or {})
    body = None
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        elif isinstance(data, bytes):
            body = data
        else:
            body = json.dumps(data).encode()
            headers["Content-Type"] = "application/json; charset=UTF-8"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            txt = r.read().decode() or "{}"
    except urllib.error.HTTPError as e:
        txt = e.read().decode()
        raise RuntimeError(f"HTTP {e.code} en {url}: {txt[:400]}") from None
    return json.loads(txt) if txt.strip().startswith("{") else {}


def access_token():
    r = _req("POST", f"{API}/v2/oauth/token/", {
        "client_key": os.environ["TIKTOK_CLIENT_KEY"],
        "client_secret": os.environ["TIKTOK_CLIENT_SECRET"],
        "grant_type": "refresh_token",
        "refresh_token": os.environ["TIKTOK_REFRESH_TOKEN"],
    }, form=True)
    if "access_token" not in r:
        raise RuntimeError(f"No se pudo renovar el token: {r}")
    print(f"::add-mask::{r['access_token']}")
    new = r.get("refresh_token")
    if new and new != os.environ["TIKTOK_REFRESH_TOKEN"]:
        print(f"::add-mask::{new}")
        if os.environ.get("GH_TOKEN"):
            import subprocess
            subprocess.run(["gh", "secret", "set", "TIKTOK_REFRESH_TOKEN", "--body", new], check=True)
            print("  token de TikTok renovado y guardado")
        else:
            print("::warning::TikTok ha renovado el token pero falta GH_PAT para guardarlo; "
                  "si la subida falla, vuelve a conectar TikTok.")
    return r["access_token"]


def upload(video, caption, mode="inbox", privacy="SELF_ONLY"):
    tok = access_token()
    auth = {"Authorization": f"Bearer {tok}"}
    size = Path(video).stat().st_size
    source = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}
    if mode == "direct":
        info = _req("POST", f"{API}/v2/post/publish/creator_info/query/", {}, auth)
        allowed = info.get("data", {}).get("privacy_level_options", [])
        if privacy not in allowed:
            print(f"  privacidad {privacy} no permitida; opciones: {allowed}")
            privacy = "SELF_ONLY" if "SELF_ONLY" in allowed else (allowed[0] if allowed else privacy)
        r = _req("POST", f"{API}/v2/post/publish/video/init/", {
            "post_info": {"title": caption[:2200], "privacy_level": privacy,
                          "disable_comment": False, "disable_duet": False, "disable_stitch": False},
            "source_info": source}, auth)
    else:
        r = _req("POST", f"{API}/v2/post/publish/inbox/video/init/", {"source_info": source}, auth)
    if r.get("error", {}).get("code") not in (None, "ok"):
        raise RuntimeError(f"TikTok rechazó la subida: {r['error']}")
    up_url, pid = r["data"]["upload_url"], r["data"]["publish_id"]
    _req("PUT", up_url, Path(video).read_bytes(),
         {"Content-Type": "video/mp4", "Content-Range": f"bytes 0-{size - 1}/{size}"})
    import time
    status = "?"
    for _ in range(12):
        st = _req("POST", f"{API}/v2/post/publish/status/fetch/", {"publish_id": pid}, auth)
        status = st.get("data", {}).get("status", "?")
        if status in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE", "FAILED"):
            break
        time.sleep(10)
    if status == "FAILED":
        raise RuntimeError(f"TikTok marcó la subida como fallida: {st.get('data', {}).get('fail_reason')}")
    msg = {"SEND_TO_USER_INBOX": "enviado a tu bandeja de TikTok: ábrelo desde la notificación y publícalo",
           "PUBLISH_COMPLETE": "publicado"}.get(status, status)
    print(f"  TikTok ({mode}): {msg}")


def main():
    if not all(os.environ.get(k) for k in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN")):
        print("Sin credenciales de TikTok: me salto la subida (el vídeo queda en Releases para descargar).")
        return
    meta = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    cfg = json.loads((Path(__file__).resolve().parent.parent / "config.json").read_text(encoding="utf-8"))
    t = cfg.get("tiktok", {})
    video = Path(sys.argv[1]).with_name(meta["video"])
    upload(video, meta["caption"], t.get("mode", "inbox"), t.get("privacy_level", "SELF_ONLY"))


if __name__ == "__main__":
    main()
