"""Canjea el código de autorización de TikTok y guarda el refresh token como secreto de GitHub.

Lo ejecuta el workflow «Conectar TikTok». Necesita los secretos TIKTOK_CLIENT_KEY,
TIKTOK_CLIENT_SECRET y GH_PAT (token de GitHub con permiso para escribir secretos).
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

REDIRECT = os.environ.get("TIKTOK_REDIRECT_URI",
                          "https://mariopenyapamplona-hub.github.io/Padel-Project/callback.html")


def post_form(url, data):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode(),
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode() or "{}")


def save_secret(name, value):
    if not os.environ.get("GH_TOKEN"):
        raise SystemExit("Falta el secreto GH_PAT: no puedo guardar el token. Revisa la guía del README.")
    subprocess.run(["gh", "secret", "set", name, "--body", value], check=True)


def main():
    code = urllib.parse.unquote(sys.argv[1].strip())
    for k in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET"):
        if not os.environ.get(k):
            raise SystemExit(f"Falta el secreto {k} en GitHub.")
    r = post_form("https://open.tiktokapis.com/v2/oauth/token/", {
        "client_key": os.environ["TIKTOK_CLIENT_KEY"], "client_secret": os.environ["TIKTOK_CLIENT_SECRET"],
        "code": code, "grant_type": "authorization_code", "redirect_uri": REDIRECT})
    if "refresh_token" not in r:
        raise SystemExit(f"TikTok no aceptó el código: {r.get('error')} {r.get('error_description')}. "
                         "Los códigos caducan en unos minutos: vuelve a conectar y ejecuta esto enseguida.")
    print(f"::add-mask::{r['refresh_token']}")
    print(f"::add-mask::{r['access_token']}")
    save_secret("TIKTOK_REFRESH_TOKEN", r["refresh_token"])
    print(f"TikTok conectado. Permisos: {r.get('scope')}. El token dura {int(r.get('refresh_expires_in', 0)) // 86400} días "
          "y se renueva solo con cada subida.")


if __name__ == "__main__":
    main()
