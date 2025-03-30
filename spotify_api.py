# MIT License
# Copyright (c) 2025 alanbalfonso
# See LICENSE file for details.

import spotipy
import os
from spotipy.oauth2 import SpotifyOAuth
from dotenv import load_dotenv, dotenv_values

#Carga de datos de .env
load_dotenv()
keys = dotenv_values()

#os.getenv(key)
sp = spotipy.Spotify(auth_manager=SpotifyOAuth(client_id=os.getenv("CLIENT_ID"),client_secret=os.getenv("CLIENT_SECRET"),redirect_uri=os.getenv("REDIRECT_URI"),scope=os.getenv("SCOPE")))

def albumsRecienGuardados() -> list:
    """
    Funcion que guarda los albums recien guardados dentro de la biblioteca del usuario

    Params:
    None

    Return:
    list: albums guardados en la bilioteca del usuario
    """
    # Limite de albumes a tomar en cuenta
    results = sp.current_user_saved_albums(limit=25)
    albums = []

    for item in results["items"]:
        album = item["album"]
        idAlbum = album["id"]
        nombreAlbum = album["name"]
        nombreArtista = album["artists"][0]["name"]
        urlAlbum = album["images"][0]["url"]
        albums.append((idAlbum, nombreAlbum, nombreArtista, urlAlbum))

    return albums
