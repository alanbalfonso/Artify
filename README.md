# Artify Studio — Galería, Collages y Pósters Musicales

**Artify** evolucionó de un script de consola a una **Web App full-stack** (FastAPI + React + Tailwind CSS) pensada para explorar, preservar y transformar las portadas de tu biblioteca musical.

## Características principales

- **Galería interactiva sin límites:** Paginación completa de tu biblioteca de Spotify (`limit=50` sin límite fijo de 25 álbumes), búsqueda instantánea, filtro por artista, ordenamiento y modo **Biblioteca Local** (`downloads/`).
- **Extracción de paletas de color:** Cada portada analiza automáticamente su color dominante y una paleta de 5 colores (copiables con un clic), permitiendo filtrar por familia cromática y ordenar tu biblioteca en **degradado arcoíris**.
- **Estudio de Collages y Wallpapers:** Genera mosaicos `3×3`, `4×4`, `5×5`, fondos para PC (`1920×1080`) y móvil (`1080×1920`) ordenados por color, luminosidad o selección personalizada, exportables en PNG HD.
- **Generador de Pósters estilo vinilo (`1200×1800` PNG):** Diseña pósters minimalistas con la portada, paleta de colores, año y tracklist en tres estilos (*Papel Galería*, *Vinilo Oscuro* y *Tinte del Álbum*).
- **Sincronización segura a disco:** Descarga y actualiza portadas cambiadas sin borrar álbumes por paginación incompleta, con soporte UTF-8 completo para nombres internacionales y limpieza segura de archivos en Windows.

---

## Estructura del proyecto

```text
Artify/
├── backend/
│   ├── app/
│   │   ├── main.py              # Entrada FastAPI + CORS
│   │   ├── config.py            # Configuración desde .env
│   │   ├── models.py            # Esquemas Pydantic
│   │   ├── routers/             # Endpoints /api/auth, /api/albums, /api/studio
│   │   └── services/            # Spotify OAuth, librería local, colores, collages y pósters
│   ├── tests/                   # Pruebas unitarias y de integración (pytest)
│   └── requirements.txt
├── frontend/                    # React + Vite + TypeScript + Tailwind CSS
├── downloads/                   # Portadas locales sincronizadas
├── .env.example
└── requirements.txt
```

---

## Configuración de Spotify API

1. Crea o abre tu aplicación en el [Spotify Developer Dashboard](https://developer.spotify.com/dashboard/applications).
2. En **Redirect URIs**, registra exactamente:
   ```text
   http://127.0.0.1:8000/api/auth/callback
   ```
3. Copia `.env.example` a `.env` (o actualiza tu `.env` existente) con tus credenciales:
   ```env
   CLIENT_ID="tu_client_id_aqui"
   CLIENT_SECRET="tu_client_secret_aqui"
   SPOTIFY_WEB_REDIRECT_URI="http://127.0.0.1:8000/api/auth/callback"
   FRONTEND_URL="http://127.0.0.1:5173"
   SCOPE="user-library-read"
   ```

> **Nota:** Aunque no conectes Spotify de inmediato, Artify funciona al instante en modo **Biblioteca Local** leyendo las portadas que ya tengas en `downloads/`.

---

## Instalación y ejecución en local

### 1. Backend (Python + FastAPI)

```sh
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend (React + Vite)

En otra terminal:

```sh
cd frontend
npm install
npm run dev
```

Abre en tu navegador: [http://127.0.0.1:5173](http://127.0.0.1:5173)

---

## Pruebas

```sh
pytest backend/tests -v
cd frontend && npm run build
```

---

## CI/CD (GitHub Actions)

El repositorio incluye flujos automatizados en `.github/workflows/`:

* **Integración Continua (`ci.yml`):** Se ejecuta en cada `push` a `main` / `develop` y en cada `pull_request` hacia `main`. Valida el backend con `pytest` en matriz de **Python 3.10, 3.11 y 3.12** y ejecuta `npm run lint` + `npm run build` del frontend en **Node 22**, guardando el artefacto `frontend-dist`.
* **Entrega Continua (`cd.yml`):** Se activa al publicar tags semánticos (`v*.*.*`, por ejemplo `git tag v2.0.0 && git push origin v2.0.0`) o de forma manual con `workflow_dispatch`. Ejecuta toda la suite de pruebas, empaqueta `artify-frontend-dist.tar.gz`, crea automáticamente una **GitHub Release** con notas de versión y, si configuras el secreto opcional `DEPLOY_HOOK_URL` en tu repositorio, dispara tu webhook de despliegue.

## Licencia

Este proyecto está bajo la licencia MIT. Consulta [LICENSE.txt](LICENSE.txt).
