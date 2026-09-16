import subprocess
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')

def generate_sumo_files():
    # 1. Definición de Nodos (C = Centro con semáforo)
    with open("nodes.nod.xml", "w") as f:
        f.write("""<nodes>
            <node id="C" x="0" y="0" type="traffic_light"/>
            <node id="N" x="0" y="100"/>
            <node id="S" x="0" y="-100"/>
            <node id="E" x="100" y="0"/>
            <node id="W" x="-100" y="0"/>
        </nodes>""")
    
    # 2. Definición de Aristas (Calles de 1 carril)
    with open("edges.edg.xml", "w") as f:
        f.write("""<edges>
            <edge id="NC" from="N" to="C" numLanes="1"/>
            <edge id="CN" from="C" to="N" numLanes="1"/>
            <edge id="SC" from="S" to="C" numLanes="1"/>
            <edge id="CS" from="C" to="S" numLanes="1"/>
            <edge id="EC" from="E" to="C" numLanes="1"/>
            <edge id="CE" from="C" to="E" numLanes="1"/>
            <edge id="WC" from="W" to="C" numLanes="1"/>
            <edge id="CW" from="C" to="W" numLanes="1"/>
        </edges>""")
    
    logging.info("Compilando red XML con netconvert...")
    subprocess.run(["netconvert", "-n", "nodes.nod.xml", "-e", "edges.edg.xml", "-o", "intersection.net.xml"])
    
    # 3. Flujo constante de vehículos
    with open("routes.rou.xml", "w") as f:
        f.write("""<routes>
            <vType id="car" accel="0.8" decel="4.5" sigma="0.5" length="5" maxSpeed="15"/>
            <flow id="flow_NS" type="car" begin="0" end="3600" probability="0.1" from="NC" to="CS"/>
            <flow id="flow_SN" type="car" begin="0" end="3600" probability="0.1" from="SC" to="CN"/>
            <flow id="flow_EW" type="car" begin="0" end="3600" probability="0.1" from="EC" to="CW"/>
            <flow id="flow_WE" type="car" begin="0" end="3600" probability="0.1" from="WC" to="CE"/>
        </routes>""")
    
    # 4. Archivo Maestro de Configuración
    with open("intersection.sumocfg", "w") as f:
        f.write("""<configuration>
            <input>
                <net-file value="intersection.net.xml"/>
                <route-files value="routes.rou.xml"/>
            </input>
        </configuration>""")
    logging.info("Entorno SUMO generado con éxito.")

if __name__ == "__main__":
    generate_sumo_files()