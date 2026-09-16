import time
import traci
from state_machine import TrafficController

TRACI_STATES = {}
NUM_CONNECTIONS = 0  # Variable global para saber cuántas luces tiene la intersección

def sumo_advance_time(duration: float):
    steps = int(duration)
    for _ in range(steps):
        traci.simulationStep()
        time.sleep(0.1) 

def sumo_light_change(state: str, is_offline: bool):
    # Parche Fase 6: Sobrescritura dinámica para emergencias
    if state == "ALL_RED_EMERGENCY":
        traci_string = "r" * NUM_CONNECTIONS
    else:
        # Fallback a todo rojo si el estado no existe en el diccionario
        traci_string = TRACI_STATES.get(state, "r" * NUM_CONNECTIONS)
        
    if traci_string:
        traci.trafficlight.setRedYellowGreenState("C", traci_string)
    
    status = "⚠️ OFFLINE/DEGRADADO" if is_offline else "✅ ONLINE"
    print(f"[SUMO GUI] Semáforo en estado {state} | Red: {status}")

def main():
    print("Iniciando Interfaz TraCI con SUMO...")
    
    # Fase 7: Se inyecta el flag --tripinfo-output para generar métricas duras
    traci.start([
        "sumo-gui", 
        "-c", "intersection.sumocfg", 
        "--tripinfo-output", "tripinfo.xml"
    ])
    
    logics = traci.trafficlight.getAllProgramLogics("C")
    sumo_phases = logics[0].phases
    
    global TRACI_STATES, NUM_CONNECTIONS
    
    # Extraemos la cantidad exacta de carriles/conexiones de SUMO (usualmente 12)
    NUM_CONNECTIONS = len(sumo_phases[0].state)
    
    TRACI_STATES = {
        "NS_GREEN": sumo_phases[0].state,
        "NS_YELLOW": sumo_phases[1].state,
        "EW_GREEN": sumo_phases[2].state,
        "EW_YELLOW": sumo_phases[3].state
    }
    
    controller = TrafficController(
        intersection_id="5208a958-dc4e-4505-babe-b32e38a55fd1",
        sleep_fn=sumo_advance_time,
        light_callback=sumo_light_change
    )
    
    try:
        controller.run()
    except KeyboardInterrupt:
        print("Apagando simulador y exportando tripinfo.xml...")
    finally:
        # Esto es vital: SUMO solo escribe el XML cuando se cierra correctamente
        traci.close()

if __name__ == "__main__":
    main()