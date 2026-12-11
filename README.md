# Táctica de pádel · vídeos diarios para TikTok (100 % gratis)

Cada día, sin que hagas nada, el sistema:

1. **Elige el guion de hoy.** Hay 26 episodios escritos en tres series que se van alternando:
   - **Empieza en pádel**: 10 tips para principiantes.
   - **Nivel intermedio**: 10 tips.
   - **Juega como un pro**: lo que hacen Tapia, Coello, Galán, Lebrón o Chingotto, aplicado a tu partido.

   Cuando se acaban, una IA gratuita (GitHub Models) sigue con *Nivel avanzado*, *Errores que te cuestan puntos* y más *Juega como un pro*.
2. **Genera la voz en off** con `edge-tts`, una voz neuronal de Microsoft, gratis y sin clave, con un tono animado. Si falla, usa `espeak-ng`, que funciona sin conexión pero suena más robótica.
3. **Dibuja el vídeo animado** en estilo pizarra holográfica: pista en perspectiva, jugadores como discos luminosos (verde los tuyos, rojo los rivales), bola a velocidad real con su trayectoria, zonas rayadas y flechas. Lleva poco texto: un gancho arriba con la palabra clave en verde. Debajo suena una base musical generada por el propio programa, sin derechos de autor. Formato vertical 1080×1920, de 25 a 35 s.
4. **Lo publica para descargar** en *Releases* de GitHub, con el texto y los hashtags para TikTok.
5. **Lo sube a TikTok** si configuras la API oficial (opcional, ver más abajo).

Todo se ejecuta en **GitHub Actions**, que es gratis. No hace falta tener el ordenador encendido.

Temas: subir y bajar de la red, bajada de pared, globo y juego en pareja.

---

## Puesta en marcha (unos 10 minutos)

1. Crea una cuenta en <https://github.com> si no tienes.
2. Crea un repositorio nuevo, por ejemplo `Padel-Project`. Público es lo más sencillo, porque así los minutos de Actions son ilimitados. Uno privado también vale: cada vídeo gasta unos 3 de los 2000 minutos gratis al mes.
3. Sube todos estos archivos al repositorio, incluida la carpeta `.github`.
4. Edita `config.json`:
   - `handle`: tu usuario de TikTok (aparece en el vídeo).
   - `start_date`: el día del episodio 1, con formato `AAAA-MM-DD`.
5. Ve a la pestaña **Actions** → *Vídeo diario de pádel* → **Run workflow** para probarlo ya.
6. Cuando termine (unos 3 minutos), el MP4 estará en **Releases** (columna derecha del repositorio), listo para descargar.
7. Para recibir un email con cada vídeo nuevo: botón **Watch** → *Custom* → marca **Releases**.

A partir de ahí se ejecuta solo todos los días a las 17:07 (hora de España en invierno) y a las 18:07 en verano. Para cambiar la hora, edita la línea `cron` de `.github/workflows/daily.yml`, que está en hora UTC.

## Subida a TikTok: qué es posible gratis

TikTok **no permite** que un programa publique vídeos **públicos** en tu cuenta hasta que audita la app (la API es gratuita, pero la aprobación no está garantizada para proyectos personales). Estas son las opciones, de más a menos recomendable:

| Opción | Coste | Tu trabajo | Resultado |
|---|---|---|---|
| **A. Programar en TikTok Studio** (web) | Gratis | ~10 min **a la semana**: descargas los 7 vídeos de Releases y los programas | Publicación pública automática, cada día a la hora que elijas. Permite programar hasta 10 días por adelantado. |
| **B. API oficial, modo `inbox`** | Gratis | 2 toques al día en el móvil | Cada día te llega el vídeo a la bandeja de TikTok y lo publicas tú. |
| **C. API oficial, modo `direct`** | Gratis | Nada | Sin auditoría, TikTok solo lo publica en **privado**. Con auditoría aprobada, en público. |

❌ **No recomiendo** los "bots" que suben vídeos con tus cookies o simulando un navegador: incumplen las normas de TikTok y pueden acabar con tu cuenta bloqueada.

### Configurar la API (opciones B y C)

1. Entra en <https://developers.tiktok.com> con tu cuenta y crea una app (gratis).
2. Añade los productos **Login Kit** y **Content Posting API** y los permisos `video.upload` y `video.publish`.
3. TikTok pide una web, términos y privacidad. Puedes usar GitHub Pages de este mismo repositorio (`https://mariopenyapamplona-hub.github.io/Padel-Project/`) y ponerla también como **Redirect URI**.
4. Mientras la app esté en revisión, puedes probarla en **Sandbox** añadiendo tu cuenta como usuario de prueba.
5. En tu ordenador, ejecuta `python src/tiktok_auth.py` y sigue los pasos. Te dará un `refresh_token`.
6. En GitHub → *Settings* → *Secrets and variables* → *Actions*, crea los secretos `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET` y `TIKTOK_REFRESH_TOKEN`.
7. En `config.json` → `tiktok.mode`, elige `"inbox"` (B) o `"direct"` (C).

Si no hay secretos, este paso se salta sin error y el vídeo sigue en Releases.

## Personalizar

- **Voz**: `config.json` → `voice`. Por ejemplo `es-ES-AlvaroNeural` (hombre, España), `es-ES-ElviraNeural` (mujer, España) o `es-MX-JorgeNeural` (México). La velocidad se cambia en `rate` y el tono en `pitch`.
- **Música de fondo**: por defecto se genera una base rítmica automática. Si prefieres otras canciones, pon archivos `.mp3` libres de derechos en `assets/music/` (por ejemplo, de la Biblioteca de audio de YouTube) y se usarán en su lugar. Con `"auto_music": false` el vídeo va sin música.
- **Guiones**: se editan en `episodes/build_bank.py`. Luego ejecuta `python episodes/build_bank.py` para regenerar `bank.json`. Cada frase lleva una animación (`play`) de `src/plays.py`, y lo que pongas entre `*asteriscos*` en `hook` o `headline` sale en verde.
- **Probar en local**: `pip install -r requirements.txt`, instala `ffmpeg`, y ejecuta `python -m src.make_episode --episode 3`.

## Estructura

```
config.json                 ajustes (usuario, fecha de inicio, voz, TikTok)
episodes/build_bank.py      guiones escritos a mano (genera bank.json)
episodes/bank.json          26 episodios en 3 series
episodes/generated.json     guiones nuevos de la IA (se crea solo)
episodes/published.log      registro diario (mantiene vivo el repositorio)
src/plays.py                biblioteca de jugadas animadas
src/render.py               dibujo de fotogramas y codificación con ffmpeg
src/tts.py                  voz en off (edge-tts, con espeak-ng de respaldo)
src/music.py                base musical automática sin derechos
src/make_episode.py         une voz, animación y texto
src/generate_episode.py     guiones nuevos con GitHub Models (gratis)
src/daily.py                el paso diario
src/tiktok_upload.py        subida con la API oficial de TikTok
src/tiktok_auth.py          obtener el token de TikTok (una sola vez)
.github/workflows/daily.yml la programación diaria
```

Nota: GitHub pausa los workflows programados de repositorios **públicos** si pasan 60 días sin actividad. El commit diario de `published.log` lo evita.
