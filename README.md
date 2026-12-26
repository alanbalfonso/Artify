# Artify Studio — Galería, Track Cards y Pósters Musicales

**Artify** es una **Web App full-stack** (FastAPI + SQLite + React 19 + Tailwind CSS) pensada para explorar, preservar y transformar las portadas de tu biblioteca musical.

## Características principales

- **Galería interactiva y sincronización completa:** Al iniciar sesión con Spotify la biblioteca se carga con paginación completa (`limit=50`), búsqueda instantánea, filtro por artista y modo **Biblioteca Local** (`downloads/`).
- **Selección y descarga en `.zip`:** Elige exactamente qué portadas quieres conservar (individuales o visibles filtradas) y descárgalas empaquetadas en `artify-portadas.zip` (con límite configurable `MAX_ZIP_ALBUMS`).
- **Extracción de paletas de color:** Cada portada analiza automáticamente su color dominante y paleta de 5 colores, permitiendo filtrar por familia cromática y ordenar en **degradado arcoíris**.
- **Estudio de Track & Lyric Cards (`1080×1080` y `1080×1920` PNG):** Estilos *Glass*, *Degradado* y *Minimal*, búsqueda automática de letras sincronizadas en **LRCLIB**, onda de audio determinista derivada de la paleta y modo *Now Playing*.
- **Generador de Pósters estilo vinilo (`1200×1800` PNG):** Tres estilos (*Papel Galería*, *Vinilo Oscuro* y *Tinte del Álbum*) con tracklist editable y códigos HEX.
- **Persistencia SQLite (WAL) y listo para dominio propio:** Sesiones, estados OAuth y cachés de colores/letras persistidos en SQLite thread-safe con migración automática desde los archivos JSON heredados, cifrado opcional de tokens OAuth (`SESSION_SECRET`) y soporte integrado para servir el SPA desde FastAPI.

---

## Estructura del proyecto

```text
Artify/
├── backend/
│   ├── app/
│   │   ├── main.py              # Entrada FastAPI, lifespan, seguridad y SPA fallback
│   │   ├── config.py            # Configuración desde variables de entorno / .env
│   │   ├── context.py           # Inyección de dependencias compartidas
│   │   ├── core/                # SQLite WAL, cifrado opcional, HttpClient, excepciones
│   │   ├── schemas/             # Modelos Pydantic por dominio (auth, albums, studio)
│   │   ├── routers/             # Endpoints delgados /api/auth, /api/albums, /api/studio
│   │   └── services/            # CatalogService, Spotify, LRCLIB, colores y rendering/
│   ├── tests/                   # Suite pytest
│   ├── pyproject.toml           # Configuración de pytest y ruff
│   ├── requirements.txt         # Dependencias de producción
│   └── requirements-dev.txt     # Dependencias de desarrollo y pruebas
├── frontend/
│   └── src/
│       ├── api/                 # Cliente HTTP tipado con AbortSignal
│       ├── hooks/               # useAuth, useLibrary, useBlobPreview, useAlbumTracks, useTrackLyrics
│       ├── features/            # gallery, poster, track-card (modularizados)
│       ├── components/          # Navbar, ErrorBoundary, StudioPreviewPane
│       └── utils/               # Utilidades de formato y nombres de archivo
├── Dockerfile                   # Build multi-stage (Node 22 + Python 3.12 + DejaVu)
└── .env.example
```

---

## Configuración de Spotify API

1. Crea o abre tu aplicación en el [Spotify Developer Dashboard](https://developer.spotify.com/dashboard/applications).
2. En **Redirect URIs**, registra exactamente:
   - Local: `http://127.0.0.1:8000/api/auth/callback`
   - Dominio propio: `https://artify.tudominio.com/api/auth/callback`
3. Copia `.env.example` a `.env` y completa tus credenciales (`CLIENT_ID`, `CLIENT_SECRET`, etc.).

> **Nota:** Artify funciona al instante en modo **Biblioteca Local** leyendo las portadas que tengas en `downloads/`.

---

## Ejecución en local

### Backend (FastAPI + SQLite)

```sh
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r backend/requirements-dev.txt
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend (React + Vite)

En otra terminal:

```sh
cd frontend
npm install
npm run dev
```

Abre en tu navegador: [http://127.0.0.1:5173](http://127.0.0.1:5173)

---

## Despliegue en dominio propio (Docker)

El `Dockerfile` multi-stage compila `frontend/dist` y lo sirve directamente desde FastAPI junto con `/api/*` y las fuentes `DejaVu` necesarias para renderizar pósters y tarjetas en Linux:

```sh
docker build -t artify-studio .
docker run -d --name artify-studio \
  -p 8000:8000 \
  --env-file .env \
  -e FRONTEND_URL="https://artify.tudominio.com" \
  -e SPOTIFY_WEB_REDIRECT_URI="https://artify.tudominio.com/api/auth/callback" \
  -e COOKIE_SECURE=true \
  -v artify-data:/app/backend/data \
  -v artify-downloads:/app/downloads \
  artify-studio
```

---

## Pruebas y calidad

```sh
ruff check backend/app backend/tests
pytest backend/tests -v

cd frontend
npm run lint -- --deny-warnings
npm test
npm run build
```

---

## CI/CD (GitHub Actions)

- **`ci.yml`:** Ejecuta `ruff`, compilación y `pytest` (Python 3.10, 3.11 y 3.12), y en frontend ejecuta `oxlint --deny-warnings`, `vitest` y `npm run build` (Node 22).
- **`cd.yml`:** Al publicar tags `v*.*.*` o ejecutar `workflow_dispatch`, valida ambas suites, empaqueta `artify-frontend-dist.tar.gz`, crea una **GitHub Release** y opcionalmente dispara `DEPLOY_HOOK_URL`.

## Licencia

Este proyecto está bajo la licencia MIT. Consulta [LICENSE.txt](LICENSE.txt).
