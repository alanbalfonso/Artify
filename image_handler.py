# MIT License
# Copyright (c) 2025 alanbalfonso
# See LICENSE file for details.

import os, requests, io, json
from spotify_api import albumsRecienGuardados

#mapeo entre nombre seguro y original (creado en guardarMetadata())
metadata_file = 'image_metadata.json'

def limpiarNombre(nombreArchivo: str) -> str:
    """
    Función para limpiar los nombres de archivo y eliminar caracteres no válidos.

    Params:
    nombreArchivo (str): nombre original

    Return:
    nombreArchivo (str): nombre original modificado
    """
    # Lista de caracteres no validos en los nombres de archivo
    invalid_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
    
    for char in invalid_chars:
        nombreArchivo = nombreArchivo.replace(char, '-')  # Reemplazamiento de los caracteres no válidos por '-'
    return nombreArchivo

def cargarMetadata() -> dict:
    """
    Funcion que carga metadatos desde un JSON si existe, si no, enviar un diccionario vacio.

    Params:
    None

    Return:
    dict: Un diccionario vacio
    """
    if os.path.exists(metadata_file):
        with open(metadata_file, 'r') as file:
            return json.load(file)
    return {}

def guardarMetadata(metadata: str) -> None:
    """
    Funcion que guarda metadata de las imagenes en un archivo JSON con el nombre metadata_file

    Params:
    metadata (str): metadata de las 

    Return:
    None
    """
    with open(metadata_file, 'w') as file:
        #convertir el texto en JSON
        json.dump(metadata, file, indent=4)

def descargarCover(urlAlbum: str, nombreAlbum: str, nombreArtista: str, carpeta: str = "downloads") -> None:
    """
    Funcion que permite descargar el cover con el nombre del album y el artista.

    Params:
    urlAlbum (str): url del album
    nombreAlbum (str): nombre del album
    nombreArtista (str): nombre del artista
    carpeta (str): carpeta creada

    Return:
    None
    """
    response = requests.get(urlAlbum)
    
    if response.status_code == 200:
        # Crear la carpeta de destino si no existe
        if not os.path.exists(carpeta):
            os.makedirs(carpeta)
        
        # Crear el nombre del archivo con el formato "album_name - artist_name"
        nombreArchivo = f"{nombreAlbum} - {nombreArtista}.jpg"
        nombreClean = limpiarNombre(nombreArchivo)  # Limpiar el nombre del archivo
        
        direccion = os.path.join(carpeta, nombreClean)
        
        # Verificar si el archivo ya existe
        if os.path.exists(direccion):
            print(f"La imagen ya existe: {direccion}, omitiendo descarga.")
            return
        
        # Guardar la imagen con el nombre limpio
        image_data = io.BytesIO(response.content)
        
        with open(direccion, 'wb') as f:
            f.write(image_data.read())
        
        print(f"Imagen guardada: {direccion}")
        
        # Usar cargarMetadata()
        metadata = cargarMetadata()
        
        # Registrar el nombre original y el nombre limpio
        metadata[nombreClean] = {'original_name': nombreArchivo}
        
        # Guardar los metadatos
        guardarMetadata(metadata)

    else:
        print(f"Error al descargar la imagen: {response.status_code}")

def borrarPortada(nombreAlbum: str, nombreArtista: str, carpeta: str = "downloads") -> None:
    """
    Eliminar la imagen del álbum si este es eliminado de la biblioteca.

    Params:
    nombreAlbum (str): Nombre del álbum.
    nombreArtista (str): Nombre del artista.
    carpeta (str): Carpeta donde se guardan las imágenes (por defecto "downloads").

    Return:
    None
    """
    nombreArchivo = f"{nombreAlbum} - {nombreArtista}.jpg"
    nombreClean = limpiarNombre(nombreArchivo)  # Limpiar el nombre del archivo
    
    ubicacionArchivo = os.path.join(carpeta, nombreClean)
    
    # Cargar los metadatos
    metadata = cargarMetadata()

    # Si existe la imagen, eliminarla
    if os.path.exists(ubicacionArchivo):
        os.remove(ubicacionArchivo)
        print(f"Imagen eliminada: {ubicacionArchivo}")
        
        # Eliminar el registro de los metadatos
        if nombreClean in metadata:
            del metadata[nombreClean]
            guardarMetadata(metadata)
    else:
        print(f"Imagen no encontrada para eliminar: {ubicacionArchivo}")

def getNombreOriginal(nombreClean: str) -> str:
    """
    Funcion para obtener el nombre original del album a partir del nombre limpio.

    parametros: nombreClean (str): nombre limpio

    Return:
    nombreClean (str): nombre limpio si no existe un nombre original
    """

    metadata = cargarMetadata()
    
    if nombreClean in metadata:
        return metadata[nombreClean]['original_name']
    return nombreClean  # Si no existe, devolver el nombre seguro por defecto

#def collage(valor: str, urlAlbum: str, numAlbums: int, carpeta: str = "collages") -> None:
#    """
#    Funcion que genera collages de albumes

#    Params:
#    valor (str): valor de la eleccion escogida por el usuario
#    urlAlbum (str): url del album
#    numAlbums (int): limite de albums definido desde spotify_apy.py
#    carpeta (str): carpeta creada

#    Return:
#    None
#    """
#    input("Quieres crear un collage con tus albumes? (S/N)")
#    match valor:
#        case 'S' | 's':
#            response = requests.get(urlAlbum)
#            if response.status_code == 200:
#            # Crear la carpeta de destino si no existe
#                if not os.path.exists(carpeta):
#                    os.makedirs(carpeta)
#            print("El orden de estos albums es aleatorio")

#            return
#        case 'N' | 'n':
#            return
#        case _:
#            print("Opcion no valida")
#            return
