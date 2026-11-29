import os
import ssl
import secrets
import logging

import psycopg

from fastapi import FastAPI, HTTPException, Header, Request


# ============================================
# CONFIGURACION DEL MONITOREO
# ============================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

logger = logging.getLogger("SecureBank.ServiceB")


# ============================================
# CONFIGURACION DE FASTAPI
# ============================================

app = FastAPI(
    title="SecureBank - Servicio de Transacciones",
    description="Microservicio protegido conectado a PostgreSQL",
    version="4.0.0"
)


# ============================================
# CONFIGURACION DE CREDENCIALES
# ============================================

SERVICE_TOKEN = os.getenv("SERVICE_TOKEN")

if not SERVICE_TOKEN:
    raise RuntimeError("No se ha configurado SERVICE_TOKEN")


# ============================================
# CONFIGURACION DE POSTGRESQL
# ============================================

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "database"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("POSTGRES_DB"),
    "user": os.getenv("POSTGRES_USER"),
    "password": os.getenv("POSTGRES_PASSWORD")
}

if not all(DB_CONFIG.values()):
    raise RuntimeError(
        "Faltan variables de configuracion de PostgreSQL"
    )


def obtener_conexion():
    return psycopg.connect(
        **DB_CONFIG,
        connect_timeout=5
    )


# ============================================
# VERIFICACION DE LA BASE DE DATOS
# ============================================

@app.on_event("startup")
def verificar_base_datos():

    try:
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()

        logger.info(
            "Conexion con PostgreSQL establecida correctamente"
        )

    except psycopg.Error:
        logger.exception(
            "No se pudo establecer conexion con PostgreSQL"
        )
        raise RuntimeError(
            "La base de datos no esta disponible"
        )


# ============================================
# MONITOREO DE SOLICITUDES HTTP
# ============================================

@app.middleware("http")
async def registrar_solicitudes(request: Request, call_next):

    origen = (
        request.client.host
        if request.client
        else "desconocido"
    )

    try:
        respuesta = await call_next(request)

        logger.info(
            "Solicitud HTTP | origen=%s | metodo=%s | ruta=%s | estado=%s",
            origen,
            request.method,
            request.url.path,
            respuesta.status_code
        )

        return respuesta

    except Exception:
        logger.exception(
            "Error interno | origen=%s | metodo=%s | ruta=%s",
            origen,
            request.method,
            request.url.path
        )
        raise


# ============================================
# ENDPOINT DE ESTADO
# ============================================

@app.get("/")
def inicio():

    return {
        "servicio": "SecureBank - Servicio B",
        "funcion": "Gestion de transacciones",
        "estado": "operativo",
        "base_datos": "PostgreSQL",
        "seguridad": "mTLS requerido"
    }


# ============================================
# AUTENTICACION MEDIANTE TOKEN
# ============================================

def verificar_token(authorization: str | None):

    if not authorization or not authorization.startswith("Bearer "):

        logger.warning(
            "Autenticacion rechazada | motivo=token_ausente"
        )

        raise HTTPException(
            status_code=401,
            detail="Autenticacion requerida"
        )

    token_recibido = authorization.removeprefix("Bearer ")

    if not secrets.compare_digest(
        token_recibido,
        SERVICE_TOKEN
    ):

        logger.warning(
            "Autenticacion rechazada | motivo=token_invalido"
        )

        raise HTTPException(
            status_code=403,
            detail="Credencial invalida"
        )

    logger.info(
        "Autenticacion aceptada | credencial de servicio valida"
    )


# ============================================
# CONSULTAR TODAS LAS TRANSACCIONES
# ============================================

@app.get("/transacciones")
def obtener_transacciones(
    authorization: str | None = Header(default=None)
):

    verificar_token(authorization)

    try:

        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        id,
                        cliente_id,
                        descripcion,
                        monto,
                        estado
                    FROM transacciones
                    ORDER BY id
                """)

                filas = cursor.fetchall()

        resultados = [
            {
                "id": fila[0],
                "cliente_id": fila[1],
                "descripcion": fila[2],
                "monto": float(fila[3]),
                "estado": fila[4]
            }
            for fila in filas
        ]

        return {
            "total": len(resultados),
            "transacciones": resultados
        }

    except psycopg.Error:

        logger.exception(
            "Error al consultar todas las transacciones"
        )

        raise HTTPException(
            status_code=500,
            detail="Error al consultar la base de datos"
        )


# ============================================
# CONSULTAR TRANSACCIONES POR CLIENTE
# ============================================

@app.get("/transacciones/cliente/{cliente_id}")
def obtener_transacciones_cliente(
    cliente_id: int,
    authorization: str | None = Header(default=None)
):

    verificar_token(authorization)

    try:

        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        id,
                        cliente_id,
                        descripcion,
                        monto,
                        estado
                    FROM transacciones
                    WHERE cliente_id = %s
                    ORDER BY id
                """, (cliente_id,))

                filas = cursor.fetchall()

        if not filas:

            raise HTTPException(
                status_code=404,
                detail="No se encontraron transacciones para este cliente"
            )

        resultados = [
            {
                "id": fila[0],
                "cliente_id": fila[1],
                "descripcion": fila[2],
                "monto": float(fila[3]),
                "estado": fila[4]
            }
            for fila in filas
        ]

        return {
            "cliente_id": cliente_id,
            "total": len(resultados),
            "transacciones": resultados
        }

    except psycopg.Error:

        logger.exception(
            "Error al consultar transacciones del cliente %s",
            cliente_id
        )

        raise HTTPException(
            status_code=500,
            detail="Error al consultar la base de datos"
        )
