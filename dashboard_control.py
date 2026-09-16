import os
import tkinter as tk
from tkinter import messagebox
import threading
import psycopg2
from dotenv import load_dotenv

# Cargar configuración y constantes
load_dotenv()
INTERSECTION_ID = "5208a958-dc4e-4505-babe-b32e38a55fd1"

class DashboardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Panel de Control Edge AI")
        self.root.geometry("400x300")
        
        tk.Label(root, text="Inyección Manual de Tráfico", font=("Arial", 12, "bold")).pack(pady=15)
        
        tk.Button(root, text="Tráfico Normal (5 veh)", bg="lightgreen", command=self.inject_normal).pack(fill="x", padx=50, pady=5)
        tk.Button(root, text="Tráfico Pesado (30 veh)", bg="orange", command=self.inject_heavy).pack(fill="x", padx=50, pady=5)
        tk.Button(root, text="🚨 REPORTAR ACCIDENTE", bg="red", fg="white", font=("Arial", 10, "bold"), command=self.report_accident).pack(fill="x", padx=50, pady=25)
        
        self.status_var = tk.StringVar()
        self.status_var.set("Estado: En espera...")
        tk.Label(root, textvariable=self.status_var, fg="gray").pack(side="bottom", pady=10)

    def _execute_queries(self, queries_with_params, success_msg):
        """Maneja la concurrencia: Ejecuta SQL en un hilo para no congelar la UI de Tkinter."""
        def task():
            try:
                conn = psycopg2.connect(
                    host=os.getenv("DB_HOST", "127.0.0.1"),
                    port=os.getenv("DB_PORT", "5432"),
                    dbname=os.getenv("DB_NAME", "postgres"),
                    user=os.getenv("DB_USER", "postgres"),
                    password=os.getenv("DB_PASSWORD", "")
                )
                conn.autocommit = True
                with conn.cursor() as cursor:
                    for query, params in queries_with_params:
                        cursor.execute(query, params)
                conn.close()
                self.root.after(0, lambda: self.status_var.set(f"Estado: {success_msg}"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error BD", str(e)))
                self.root.after(0, lambda: self.status_var.set("Estado: Error de red"))
        
        threading.Thread(target=task, daemon=True).start()

    def inject_normal(self):
        self.status_var.set("Inyectando métrica...")
        q = "INSERT INTO traffic_metrics (intersection_id, vehicle_count) VALUES (%s, %s);"
        self._execute_queries([(q, (INTERSECTION_ID, 5))], "✅ Tráfico normal registrado")

    def inject_heavy(self):
        self.status_var.set("Inyectando métrica...")
        q = "INSERT INTO traffic_metrics (intersection_id, vehicle_count) VALUES (%s, %s);"
        self._execute_queries([(q, (INTERSECTION_ID, 30))], "📈 Tráfico pesado registrado")

    def report_accident(self):
        self.status_var.set("Reportando anomalía...")
        q1 = "INSERT INTO traffic_metrics (intersection_id, vehicle_count, anomaly_detected) VALUES (%s, %s, %s);"
        q2 = "INSERT INTO security_logs (intersection_id, event_type, description) VALUES (%s, %s, %s);"
        
        params1 = (INTERSECTION_ID, 0, True)
        params2 = (INTERSECTION_ID, "ACCIDENT_DETECTED", "Anomalía crítica reportada vía Dashboard.")
        
        self._execute_queries([(q1, params1), (q2, params2)], "🚨 Accidente emitido a la FSM")

if __name__ == "__main__":
    root = tk.Tk()
    app = DashboardApp(root)
    root.mainloop()