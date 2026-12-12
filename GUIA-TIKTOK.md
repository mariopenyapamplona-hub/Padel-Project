# Guía: que los vídeos se suban solos a TikTok

Todo es gratis. Tardarás unos 20-30 minutos, y solo hay que hacerlo **una vez**.

> **Lo que conviene saber antes de empezar:** TikTok solo deja publicar en **público** de forma automática a las apps que ha **auditado**.
> - **Mientras no te auditen**, el vídeo llega cada día a tu **bandeja de TikTok** (te llega una notificación) y lo publicas con 2 toques.
> - **Cuando aprueben la auditoría**, cambiamos un ajuste y se publica solo, en público.
>
> La auditoría se solicita gratis desde el panel de desarrollador, pero TikTok decide si la aprueba.

---

## 1. Activar la web de la app (2 min)

TikTok pide una web con política de privacidad. Ya está hecha, en la carpeta `docs/`. Solo hay que publicarla:

1. En GitHub, abre tu repositorio → **Settings** → **Pages**.
2. En *Build and deployment*: **Source** = *Deploy from a branch*, **Branch** = `main` y carpeta `/docs`. Pulsa **Save**.
3. Al cabo de 1-2 minutos estará en: <https://mariopenyapamplona-hub.github.io/Padel-Project/>

## 2. Crear la app en TikTok (10-15 min)

1. Entra en <https://developers.tiktok.com>, pulsa **Log in** con tu cuenta de TikTok y acepta las condiciones de desarrollador.
2. Ve a **Manage apps → Connect an app** (o *Create app*) y crea una app de tipo **Individual / personal**.
3. Rellena los datos:
   - **App name:** `EasyPadel Publisher`
   - **App icon:** el archivo `docs/icon.png` del repositorio (es tu foto de perfil).
   - **Category:** *Entertainment* o *Sports*.
   - **Description:** `Personal tool that publishes my own daily padel tactics videos to my TikTok account.`
   - **Terms of Service URL:** `https://mariopenyapamplona-hub.github.io/Padel-Project/terminos.html`
   - **Privacy Policy URL:** `https://mariopenyapamplona-hub.github.io/Padel-Project/privacidad.html`
   - **Platforms:** marca **Web** y como *Website URL* pon `https://mariopenyapamplona-hub.github.io/Padel-Project/`
4. En **Products**, añade:
   - **Login Kit**. En *Redirect URI* pon exactamente:
     `https://mariopenyapamplona-hub.github.io/Padel-Project/callback.html`
   - **Content Posting API**. Activa **Direct Post** si te da la opción.
5. En **Scopes**, comprueba que están `user.info.basic`, `video.upload` y `video.publish`.
6. **Sandbox:** si tu app tiene modo *Sandbox*, entra en **Sandbox → Target users** y añade tu cuenta de TikTok. Así puedes probar sin esperar a la revisión.
7. Pulsa **Submit for review**. Mientras esperas, puedes seguir con la guía usando el Sandbox.
8. Apunta el **Client key** y el **Client secret** (en *App details*).

## 3. Guardar las claves en GitHub (5 min)

1. **Crea un token de GitHub** para que el sistema pueda renovar solo el acceso a TikTok:
   - Abre <https://github.com/settings/personal-access-tokens/new>.
   - *Token name:* `padel-bot`. *Expiration:* lo máximo que te deje (puedes renovarlo cuando caduque).
   - *Repository access:* **Only select repositories** → `Padel-Project`.
   - *Permissions → Repository permissions → **Secrets***: **Read and write**.
   - Pulsa **Generate token** y copia el token.
2. En tu repositorio → **Settings → Secrets and variables → Actions → New repository secret**, crea estos tres:

| Nombre | Valor |
|---|---|
| `TIKTOK_CLIENT_KEY` | el Client key de tu app de TikTok |
| `TIKTOK_CLIENT_SECRET` | el Client secret de tu app de TikTok |
| `GH_PAT` | el token de GitHub del paso anterior |

Nunca pegues estas claves en un chat ni en ningún archivo. Solo van en los secretos de GitHub.

## 4. Conectar tu cuenta de TikTok (2 min)

1. Abre <https://mariopenyapamplona-hub.github.io/Padel-Project/conectar.html>.
2. Pega el **Client key** (el *secret* no) y pulsa **Conectar con TikTok**. Acepta los permisos.
3. Te devuelve a una página con un **código**. Pulsa **Copiar código**. Caduca en pocos minutos.
4. Pulsa el enlace al workflow **«Conectar TikTok»** → **Run workflow** → pega el código → **Run workflow**.
5. Si sale en verde, ya está conectado.

## 5. Listo

Cada día, después de crear el vídeo, el sistema lo sube a TikTok:
- **Sin auditoría:** te llega una notificación de TikTok con el vídeo en la bandeja de entrada. Lo abres, revisas el texto (ya va puesto) y publicas.
- **Con la auditoría aprobada:** en `config.json` cambia `"mode": "inbox"` por `"mode": "direct"` y `"privacy_level"` por `"PUBLIC_TO_EVERYONE"` (o pídeme que lo haga). A partir de ahí se publica solo.

Para lanzar una subida de prueba sin esperar al día siguiente: **Actions → Vídeo diario de pádel → Run workflow**.

### Si algo falla
- **El paso «Subir a TikTok» sale en naranja o rojo:** suele ser que falta algún secreto o que caducó el acceso. Repite el paso 4.
- **«unaudited_client_can_only_post_to_private_accounts»:** estás en modo `direct` sin auditoría. Vuelve a `inbox`.
- **Te pide reconectar al cabo de un año:** el acceso de TikTok dura 365 días. Repite el paso 4.
