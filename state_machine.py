import time
import logging
import threading
from database import get_connection

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class TrafficController:
    """
    Motor de Estados Finita (FSM) Nivel Producción con Consciencia de Red.
    Implementa un Kill Switch de Aislamiento Automático ante ataques o caídas críticas.
    """
    
    def __init__(self, intersection_id: str, sleep_fn=time.sleep, light_callback=None):
        self.intersection_id = intersection_id
        self.current_state = "NS_GREEN"
        
        # --- Inyección de Dependencias ---
        self.sleep_fn = sleep_fn
        self.light_callback = light_callback or self._default_light_callback
        
        # --- Variables de Ciberseguridad (Kill Switch) ---
        self.consecutive_db_failures = 0
        self.is_offline_mode = False
        self.state_lock = threading.Lock() # Protege las variables compartidas entre hilos
        
        # --- Modos de Operación ---
        self.normal_states = {
            "NS_GREEN": {"duration": 3.0, "next": "NS_YELLOW"},
            "NS_YELLOW": {"duration": 1.0, "next": "EW_GREEN"},
            "EW_GREEN": {"duration": 3.0, "next": "EW_YELLOW"},
            "EW_YELLOW": {"duration": 1.0, "next": "NS_GREEN"}
        }
        
        # Modo Degradado: Tiempos de seguridad obligatorios si se pierde la red
        self.fallback_states = {
            "NS_GREEN": {"duration": 5.0, "next": "NS_YELLOW"},
            "NS_YELLOW": {"duration": 2.0, "next": "EW_GREEN"},
            "EW_GREEN": {"duration": 5.0, "next": "EW_YELLOW"},
            "EW_YELLOW": {"duration": 2.0, "next": "NS_GREEN"}
        }
        
        try:
            self.conn = get_connection()
            self.conn.autocommit = True 
        except Exception as e:
            logging.error(f"[ALERTA INICIAL] Fallo al conectar a PostgreSQL: {e}")
            self.conn = None

    def _default_light_callback(self, state: str, is_offline: bool):
        """Callback por defecto para el manejo visual de las luces"""
        mode_str = "[MODO DEGRADADO - OFFLINE]" if is_offline else "[MODO NORMAL]"
        logging.info(f"🚥 {mode_str} Fase: {state}")

    def _sync_state_to_db(self, state_to_sync: str):
        """
        [CRÍTICO: FAIL-SAFE & KILL SWITCH]
        """
        if self.is_offline_mode:
            return
            
        try:
            if self.conn is None or self.conn.closed != 0:
                raise Exception("Conexión con BD previamente cerrada o nula.")
                
            with self.conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE intersections 
                    SET current_mode = %s, last_heartbeat = NOW()
                    WHERE id = %s;
                """, (state_to_sync, self.intersection_id))
                logging.info(f"Sincronización DB Exitosa -> {state_to_sync}")
                
            with self.state_lock:
                self.consecutive_db_failures = 0
                
        except Exception as e:
            logging.error(f"[ALERTA TELEMETRÍA] Falla de escritura: {e}")
            
            with self.state_lock:
                self.consecutive_db_failures += 1
                logging.warning(f"⚠️ Fallo consecutivo de BD: {self.consecutive_db_failures}/3")
                
                if self.consecutive_db_failures >= 3 and not self.is_offline_mode:
                    self.is_offline_mode = True
                    logging.critical("🚨 [KILL SWITCH ACTIVADO] Amenaza de red o caída detectada.")
                    logging.critical("🚨 [AISLAMIENTO] Sellando comunicaciones locales y forzando modo degradado...")

    def _calculate_dynamic_duration(self, state: str, base_duration: float) -> float:
        """
        Consulta la DB para ajustar el tiempo verde basado en la telemetría IA.
        Ignora la base de datos totalmente si el Kill Switch (is_offline_mode) está activo.
        """
        if self.is_offline_mode:
            return self.fallback_states[state]["duration"]
            
        # Solo calculamos compensación para las luces verdes
        if not state.endswith("_GREEN"):
            return base_duration
            
        try:
            if self.conn and self.conn.closed == 0:
                with self.conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT COALESCE(AVG(vehicle_count), 0)
                        FROM traffic_metrics
                        WHERE intersection_id = %s 
                          AND timestamp >= NOW() - INTERVAL '5 seconds';
                    """, (self.intersection_id,))
                    
                    avg_vehicles = float(cursor.fetchone()[0])
                    
                    if avg_vehicles > 15:
                        logging.info(f"📈 Alto Tráfico ({avg_vehicles:.1f} veh/seg). +5s de compensación asignados.")
                        return base_duration + 5.0
        except Exception as e:
            logging.error(f"Error consultando métricas de IA: {e}")
            
        return base_duration

    def _check_anomaly(self) -> bool:
        """Verifica si el último registro de tráfico (menos de 5s) indica un accidente."""
        if self.is_offline_mode:
            return False
            
        try:
            if self.conn and self.conn.closed == 0:
                with self.conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT anomaly_detected
                        FROM traffic_metrics
                        WHERE intersection_id = %s 
                        ORDER BY timestamp DESC LIMIT 1;
                    """, (self.intersection_id,))
                    result = cursor.fetchone()
                    # Retorna True solo si se detectó anomalía recientemente
                    return result[0] if result else False
        except Exception as e:
            logging.error(f"Error consultando anomalías: {e}")
        return False

    def run(self):
        """Main Loop del Controlador con Detección de Anomalías"""
        logging.info(f"Iniciando Motor FSM. Intersección ID: {self.intersection_id}")
        
        while True:
            # 1. Prioridad Máxima: Fallback de Accidentes
            if self._check_anomaly():
                logging.critical("🚨 ACCIDENTE DETECTADO: Forzando intersección a Modo Seguro (ALL_RED).")
                current_phase = "ALL_RED_EMERGENCY"
                duration = 3.0 # Reevalúa el estado cada 3 segundos
                next_state = self.current_state # Pausa el ciclo lógico, no avanza
            else:
                # 2. Flujo Normal o Modo Kill Switch
                states_config = self.fallback_states if self.is_offline_mode else self.normal_states
                config = states_config[self.current_state]
                current_phase = self.current_state
                duration = self._calculate_dynamic_duration(current_phase, config["duration"])
                next_state = config["next"]
            
            # 3. Despachar telemetría y ejecutar luces
            telemetry_thread = threading.Thread(
                target=self._sync_state_to_db, 
                args=(current_phase,), 
                daemon=True
            )
            telemetry_thread.start()
            
            self.light_callback(current_phase, self.is_offline_mode)
            self.sleep_fn(duration)
            
            # 4. Transicionar (Si hubo accidente, next_state evita que el ciclo avance)
            self.current_state = next_state


if __name__ == "__main__":
    TEST_INTERSECTION_ID = "5208a958-dc4e-4505-babe-b32e38a55fd1"
    controller = TrafficController(TEST_INTERSECTION_ID)
    try:
        controller.run()
    except KeyboardInterrupt:
        logging.info("Apagado manual del controlador.")