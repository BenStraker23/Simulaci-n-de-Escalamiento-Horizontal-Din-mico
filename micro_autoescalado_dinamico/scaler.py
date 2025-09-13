import time
import subprocess
from datetime import datetime, timedelta


ACCESS_LOG = "logs/access.log"

SERVICE_NAME = "web"

MIN_INSTANCES = 1
MAX_INSTANCES = 5

RPS_THRESHOLD = 10

CHECK_INTERVAL = 5

def count_requests_last_interval(log_path, interval_seconds):
    try:
        now = datetime.now()
        cutoff = now - timedelta(seconds=interval_seconds)
        count = 0
        with open(log_path, "r") as log:
            for line in log.readlines():
                if "[" in line:
                    try:
                        timestamp_str = line.split("]")[0][1:]
                        timestamp = datetime.strptime(timestamp_str.split(" +")[0], "%d/%b/%Y:%H:%M:%S")
                        if timestamp > cutoff:
                            count += 1
                    except Exception:
                        continue
        return count
    except FileNotFoundError:
        print("Archivo de log no encontrado.")
        return 0

def get_current_scale(service):
    try:
        result = subprocess.check_output(["docker", "compose", "ps", "--services", "--filter", f"name={service}"])
        instances = [line for line in result.decode().split("\n") if service in line]
        return len(instances)
    except Exception as e:
        print("Error al obtener el número de instancias:", e)
        return MIN_INSTANCES

def scale_service(service, instances):
    print(f"➡️ Escalando {service} a {instances} instancias...")
    subprocess.run(["docker", "compose", "up", "-d", "--scale", f"{service}={instances}"])

def main():
    current_instances = MIN_INSTANCES
    while True:
        print("\n📊 Verificando tráfico entrante...")
        rps = count_requests_last_interval(ACCESS_LOG, CHECK_INTERVAL)
        rps_per_sec = rps / CHECK_INTERVAL
        print(f"🔎 RPS promedio: {rps_per_sec:.2f} req/s | Instancias actuales: {current_instances}")
        if rps_per_sec > RPS_THRESHOLD and current_instances < MAX_INSTANCES:
            current_instances += 1
            scale_service(SERVICE_NAME, current_instances)
        elif rps_per_sec < (RPS_THRESHOLD / 2) and current_instances > MIN_INSTANCES:
            current_instances -= 1
            scale_service(SERVICE_NAME, current_instances)
        else:
            print("✅ No se requiere escalado en este momento.")
        with open(ACCESS_LOG, "w") as f:
            pass
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()