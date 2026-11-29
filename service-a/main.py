import os
import ssl

import httpx
from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="SecureBank - Servicio de Clientes",
    description="Microservicio encargado de gestionar clientes ficticios",
    version="3.0.1"
)

# Direccion HTTPS interna del Servicio B
SERVICIO_B_URL = "https://service-b:8000"

# Rutas de los certificados mTLS
CA_CERT = "/certs/ca.crt"
CLIENT_CERT = "/certs/service-a.crt"
CLIENT_KEY = "/certs/service-a.key"

# Credencial compartida entre microservicios
SERVICE_TOKEN = os.getenv("SERVICE_TOKEN")

if not SERVICE_TOKEN:
    raise RuntimeError("No se ha configurado SERVICE_TOKEN")

# Configurar contexto SSL para autenticacion mutua
SSL_CONTEXT = ssl.create_default_context(
    cafile=CA_CERT
)

SSL_CONTEXT.load_cert_chain(
    certfile=CLIENT_CERT,
    keyfile=CLIENT_KEY
)

# Base de datos temporal con informacion ficticia
clientes = [
    {
        "id": 1,
        "nombre": "Carlos Mendoza",
        "correo": "carlos@securebank.test",
        "tipo": "Personal"
    },
    {
        "id": 2,
        "nombre": "Maria Torres",
        "correo": "maria@securebank.test",
        "tipo": "Personal"
    },
    {
        "id": 3,
        "nombre": "Andres Rivera",
        "correo": "andres@securebank.test",
        "tipo": "Empresarial"
    }
]


# Verificar que el servicio esta funcionando
@app.get("/")
def inicio():
    return {
        "servicio": "SecureBank - Servicio A",
        "funcion": "Gestion de clientes",
        "estado": "operativo",
        "seguridad": "mTLS configurado para comunicacion con Servicio B"
    }


# Consultar todos los clientes
@app.get("/clientes")
def obtener_clientes():
    return {
        "total": len(clientes),
        "clientes": clientes
    }


# Consultar un cliente por su identificador
@app.get("/clientes/{cliente_id}")
def obtener_cliente(cliente_id: int):
    for cliente in clientes:
        if cliente["id"] == cliente_id:
            return cliente

    raise HTTPException(
        status_code=404,
        detail="Cliente no encontrado"
    )


# Consultar transacciones mediante HTTPS y mTLS
@app.get("/clientes/{cliente_id}/transacciones")
async def consultar_transacciones(cliente_id: int):

    cliente = next(
        (c for c in clientes if c["id"] == cliente_id),
        None
    )

    if cliente is None:
        raise HTTPException(
            status_code=404,
            detail="Cliente no encontrado"
        )

    try:
        async with httpx.AsyncClient(
            timeout=5.0,
            verify=SSL_CONTEXT
        ) as client:

            respuesta = await client.get(
                f"{SERVICIO_B_URL}/transacciones/cliente/{cliente_id}",
                headers={
                    "Authorization": f"Bearer {SERVICE_TOKEN}"
                }
            )

            respuesta.raise_for_status()
            datos_transacciones = respuesta.json()

        return {
            "cliente": cliente,
            "transacciones": datos_transacciones
        }

    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=error.response.status_code,
            detail="Error al consultar las transacciones"
        )

    except httpx.RequestError as error:
        print(f"Error de comunicacion mTLS: {error}")

        raise HTTPException(
            status_code=503,
            detail="No se pudo establecer comunicacion segura con el Servicio B"
        )
