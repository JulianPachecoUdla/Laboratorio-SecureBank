import os
import logging
import psycopg

from fastapi import FastAPI, Request

# ============================================
# CONFIGURACION DEL MONITOREO
# ============================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

logger = logging.getLogger("SecureBank.Vulnerable.ServiceB")

# ============================================
# CONFIGURACION DE FASTAPI
# ============================================

app = FastAPI(
    title="SecureBank - Servicio B Vulnerable",
    description="Version experimental sin autenticacion",
    version="1.0.0"
)

# ============================================
# CONFIGURACION DE POSTGRESQL
# ============================================

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "database-vulnerable"),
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
            "Conexion con PostgreSQL vulnerable establecida"
        )

    except psycopg.Error:
        logger.exception(
            "No se pudo establecer conexion con PostgreSQL"
        )
        raise RuntimeError(
            "La base de datos no esta disponible"
        )


# ============================================
# MONITOREO DE SOLICITUDES
# ============================================

@app.middleware("http")
async def registrar_solicitudes(request: Request, call_next):

    origen = (
        request.client.host
        if request.client
        else "desconocido"
    )

    respuesta = await call_next(request)

    logger.warning(
        "ESCENARIO VULNERABLE | origen=%s | metodo=%s | ruta=%s | estado=%s | autenticacion=no_requerida",
        origen,
        request.method,
        request.url.path,
        respuesta.status_code
    )

    return respuesta


# ============================================
# ENDPOINT DE ESTADO
# ============================================

@app.get("/")
def inicio():
    return {
        "servicio": "SecureBank - Servicio B",
        "estado": "operativo",
        "escenario": "vulnerable",
        "autenticacion": "no requerida",
        "cifrado_mtls": "no implementado"
    }


# ============================================
# CONSULTAR TODAS LAS TRANSACCIONES
# SIN AUTENTICACION
# ============================================

@app.get("/transacciones")
def obtener_transacciones():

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
        return {
            "error": "Error al consultar la base de datos"
        }


# ============================================
# CONSULTAR TRANSACCIONES POR CLIENTE
# SIN AUTENTICACION
# ============================================

@app.get("/transacciones/cliente/{cliente_id}")
def obtener_transacciones_cliente(cliente_id: int):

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
            return {
                "mensaje": "No se encontraron transacciones"
            }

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
        return {
            "error": "Error al consultar la base de datos"
        }
