import os
import time
import logging
import psycopg2
from dotenv import load_dotenv

# Configuración básica de logging para auditoría local
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Cargar variables de entorno desde el archivo .env
load_dotenv()

def get_connection():
    """
    Establece y retorna una conexión a la base de datos PostgreSQL.
    Implementa un mecanismo de reconexión infinita (Kill Switch pasivo) 
    para tolerar caídas del servicio de base de datos en el Edge.
    """
    while True:
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST", "127.0.0.1"),
                port=os.getenv("DB_PORT", "5432"),
                dbname=os.getenv("DB_NAME", "postgres"),
                user=os.getenv("DB_USER", "postgres"),
                password=os.getenv("DB_PASSWORD", "")
            )
            logging.info("Conexión a PostgreSQL establecida correctamente.")
            return conn
        except psycopg2.OperationalError as e:
            logging.error(f"Pérdida de conexión con PostgreSQL. Reintentando en 5 segundos... Error: {e}")
            time.sleep(5)