import cv2
import logging
from ultralytics import YOLO
from database import get_connection

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

def run_vision_module(intersection_id: str, video_path: str):
    logging.info("🧠 Cargando modelo YOLOv8 Nano en CPU...")
    model = YOLO('yolov8n.pt')
    
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        logging.error(f"Error crítico: No se encontró el video {video_path}")
        return

    # Clases COCO: 2=car, 3=motorcycle, 5=bus, 7=truck
    VEHICLE_CLASSES = {2, 3, 5, 7}
    frame_count = 0
    
    try:
        conn = get_connection()
        conn.autocommit = True
    except Exception as e:
        logging.error(f"Fallo de conexión DB en Visión: {e}")
        return

    logging.info("👁️ Procesamiento de video iniciado...")
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0) # Bucle infinito simulando un feed en vivo
            continue
            
        frame_count += 1
        
        # Procesar 1 frame de cada 30 (Lectura a 1 FPS para no saturar Edge CPU)
        if frame_count % 30 == 0:
            results = model(frame, verbose=False)[0]
            vehicle_count = 0
            
            for box in results.boxes:
                if int(box.cls[0]) in VEHICLE_CLASSES:
                    vehicle_count += 1
            
            # Ingesta Asíncrona a la Base de Datos
            if conn and conn.closed == 0:
                try:
                    with conn.cursor() as cursor:
                        cursor.execute("""
                            INSERT INTO traffic_metrics (intersection_id, vehicle_count)
                            VALUES (%s, %s);
                        """, (intersection_id, vehicle_count))
                    logging.info(f"📸 YOLO detectó {vehicle_count} vehículos. Métrica insertada.")
                except Exception as e:
                    logging.error(f"Fallo al insertar métrica: {e}")

if __name__ == "__main__":
    TEST_INTERSECTION_ID = "5208a958-dc4e-4505-babe-b32e38a55fd1"
    run_vision_module(TEST_INTERSECTION_ID, "trafico.mp4")