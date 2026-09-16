import os
import xml.etree.ElementTree as ET

def analyze_trip_metrics(file_path="tripinfo.xml"):
    """
    Parsea el archivo XML de SUMO y calcula métricas clave para la sustentación.
    """
    if not os.path.exists(file_path):
        print(f"❌ Error: No se encontró '{file_path}'.")
        print("Debes ejecutar sumo_runner.py, dejar pasar algunos vehículos y detenerlo con Ctrl+C.")
        return

    print("📊 Procesando telemetría de viajes...\n")
    
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()
        
        total_waiting_time = 0.0
        total_duration = 0.0
        vehicle_count = 0
        
        # Iterar sobre todos los elementos <tripinfo> generados por los vehículos que salieron del mapa
        for trip in root.findall('tripinfo'):
            total_waiting_time += float(trip.get('waitingTime', 0))
            total_duration += float(trip.get('duration', 0))
            vehicle_count += 1
            
        if vehicle_count == 0:
            print("⚠️ No hay datos suficientes. Ningún vehículo completó su viaje durante la simulación.")
            return
            
        avg_wait = total_waiting_time / vehicle_count
        avg_dur = total_duration / vehicle_count
        
        print("="*50)
        print("🚦 RESULTADOS DEL TEST DE TRÁFICO")
        print("="*50)
        print(f"▶ Vehículos analizados      : {vehicle_count}")
        print(f"▶ Tiempo de espera promedio : {avg_wait:.2f} segundos")
        print(f"▶ Duración del viaje (prom) : {avg_dur:.2f} segundos")
        print("="*50)
        
    except ET.ParseError as e:
        print(f"❌ Error al leer el XML. Archivo corrupto o incompleto: {e}")

if __name__ == "__main__":
    analyze_trip_metrics()