"""Se ejecuta UNA vez en tu ordenador para obtener el TIKTOK_REFRESH_TOKEN.

  python src/tiktok_auth.py

Pide client key, client secret y la Redirect URI que registraste en developers.tiktok.com.
Abre el enlace que imprime, autoriza, y pega la URL a la que te redirige TikTok.
"""
import json
import secrets
import urllib.parse
import urllib.request

ck = input("Client key: ").strip()
cs = input("Client secret: ").strip()
redirect = input("Redirect URI registrada (p. ej. https://mariopenyapamplona-hub.github.io/Padel-Project/): ").strip()
state = secrets.token_urlsafe(8)
url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
    "client_key": ck, "scope": "user.info.basic,video.upload,video.publish",
    "response_type": "code", "redirect_uri": redirect, "state": state})
print("\n1) Abre esto en el navegador y autoriza:\n\n" + url + "\n")
back = input("2) Pega aquí la URL completa a la que te ha llevado: ").strip()
code = urllib.parse.parse_qs(urllib.parse.urlparse(back).query)["code"][0]
body = urllib.parse.urlencode({"client_key": ck, "client_secret": cs, "code": code,
                               "grant_type": "authorization_code", "redirect_uri": redirect}).encode()
req = urllib.request.Request("https://open.tiktokapis.com/v2/oauth/token/", data=body,
                             headers={"Content-Type": "application/x-www-form-urlencoded"})
with urllib.request.urlopen(req) as r:
    data = json.load(r)
if "refresh_token" not in data:
    raise SystemExit(f"Error: {data}")
print("\nGuarda esto como secreto TIKTOK_REFRESH_TOKEN en GitHub (caduca en ~1 año):\n")
print(data["refresh_token"])
