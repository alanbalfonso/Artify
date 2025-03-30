# MIT License
# Copyright (c) 2025 alanbalfonso
# See LICENSE file for details.

import time
from spotify_api import albumsRecienGuardados
from image_handler import descargarCover, borrarPortada

RUN_DURATION = 60 * 60  # 1 hora

def main() -> None:
    print("ARTIFY - Made by: Alan Bauza")
    print("Iniciando monitoreo de la biblioteca de Spotify...")

    albumsDescargados = {}

    while True:
        albums = albumsRecienGuardados()

        # Descargar imágenes de álbumes agregados recientemente
        for idAlbum, nombreAlbum, nombreArtista, urlAlbums in albums:
            if idAlbum not in albumsDescargados:
                descargarCover(urlAlbums, nombreAlbum, nombreArtista)
                albumsDescargados[idAlbum] = (nombreAlbum, nombreArtista)

        # Eliminar imágenes de álbumes eliminados de la biblioteca
        for idAlbum in list(albumsDescargados.keys()):
            if idAlbum not in [a[0] for a in albums]:
                nombreAlbum, nombreArtista = albumsDescargados.pop(idAlbum)
                borrarPortada(nombreAlbum, nombreArtista)

        time.sleep(5)  # Revisar cambios cada 5 segundos

if __name__ == "__main__":
    main()
