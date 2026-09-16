import os
import time
import logging
import psycopg2
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
load_dotenv()

def simulate_attack():
    logging.warning("⚠️ Preparando misil de prueba contra la red del semáforo...")
    time.sleep(2)
    
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME", "postgres"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "")
        )
        conn.autocommit = True
        cursor = conn.cursor()
        
        logging.info("🧨 Lanzando ataque: Ejecutando 'pg_terminate_backend'...")
        
        # Destruye todas las conexiones activas a la base de datos excepto la de este script
        cursor.execute("""
            SELECT pg_terminate_backend(pid) 
            FROM pg_stat_activity 
            WHERE datname = %s AND pid <> pg_backend_pid();
        """, (os.getenv("DB_NAME", "postgres"),))
        
        logging.info("💥 Ataque exitoso. Conexiones cortadas. Revisa la terminal del semáforo.")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        logging.error(f"Error al simular ataque: {e}")

if __name__ == "__main__":
    simulate_attack()