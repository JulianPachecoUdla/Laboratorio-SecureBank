import urllib.request
import json

URL = "http://service-b-vulnerable:8000/transacciones"

print("=" * 60)
print("SIMULACION DE ACCESO NO AUTORIZADO - SECUREBANK")
print("=" * 60)
print("Destino:", URL)
print("Autenticacion: ninguna")
print("Certificado mTLS: ninguno")
print()

try:
    solicitud = urllib.request.Request(
        URL,
        method="GET"
    )

    with urllib.request.urlopen(solicitud, timeout=10) as respuesta:
        contenido = json.loads(respuesta.read().decode("utf-8"))

        print("ACCESO NO AUTORIZADO EXITOSO")
        print("Codigo HTTP:", respuesta.status)
        print()
        print("Informacion obtenida:")
        print(json.dumps(contenido, indent=4, ensure_ascii=False))

except Exception as error:
    print("No se pudo completar la solicitud:")
    print(type(error).__name__, error)
