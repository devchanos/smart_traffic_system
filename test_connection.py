import logging
from database import get_connection

def test_system_start_log():
    # 1. Obtener la conexión usando nuestro módulo robusto
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # 2. Crear una intersección mock para satisfacer el Foreign Key de security_logs
        cursor.execute("""
            INSERT INTO intersections (name, current_mode, is_online)
            VALUES ('Cruce Edge - Nodo 01', 'normal', true)
            RETURNING id;
        """)
        intersection_id = cursor.fetchone()[0]
        logging.info(f"Intersección de prueba creada con ID: {intersection_id}")
        
        # 3. Insertar el evento de auditoría
        cursor.execute("""
            INSERT INTO security_logs (intersection_id, event_type, description)
            VALUES (%s, %s, %s)
        """, (intersection_id, 'system_start', 'Inicio del sistema del controlador Python en el Edge.'))
        
        # 4. Confirmar la transacción
        conn.commit()
        logging.info("Evento 'system_start' registrado exitosamente en security_logs.")
        
    except Exception as e:
        # Si algo falla, revertimos cualquier cambio parcial para mantener la consistencia
        conn.rollback()
        logging.error(f"Error durante la transacción de prueba: {e}")
        
    finally:
        # 5. Liberar los recursos
        cursor.close()
        conn.close()
        logging.info("Conexión a la base de datos cerrada de forma segura.")

if __name__ == "__main__":
    test_system_start_log()