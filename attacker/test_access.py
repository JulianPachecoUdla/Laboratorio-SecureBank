from urllib.request import urlopen
from urllib.error import HTTPError, URLError
import json

# Solicitud de prueba a Servicio B dentro de la red local de Docker
URL = "http://service-b:8000/transacciones"


def probar_acceso():
    print(f"Probando acceso a: {URL}")

    try:
        with urlopen(URL, timeout=5) as respuesta:
            contenido = respuesta.read().decode("utf-8")

            print(f"Codigo HTTP: {respuesta.status}")
            print("Respuesta del Servicio B:")

            datos = json.loads(contenido)
            print(json.dumps(datos, indent=2, ensure_ascii=False))

    except HTTPError as error:
        print(f"El servicio respondió con el código HTTP: {error.code}")
        print(error.read().decode("utf-8"))

    except URLError as error:
        print(f"No se pudo conectar con Servicio B: {error.reason}")


if __name__ == "__main__":
    probar_acceso()