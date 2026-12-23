# Arquivo: simulador_iot.py
# Adaptado da Pratica Guiada 6 (Lab 4) - Identificador: aluno-1634
import json
import random
import time
import uuid
from datetime import datetime, timezone

DEVICE_ID = "sensor-1634"


def gerar_evento():
    return {
        "event_id": str(uuid.uuid4()),
        "device_id": DEVICE_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperatura_c": round(random.uniform(18.0, 42.0), 2),
        "umidade_pct": round(random.uniform(30.0, 85.0), 1),
    }


def gerar_lote_com_anomalias(qtd_validos=5):
    eventos = [gerar_evento() for _ in range(qtd_validos)]

    # Injeta 1 evento duplicado propositalmente (mesmo event_id do 2o evento valido)
    evento_duplicado = dict(eventos[1])
    eventos.insert(3, evento_duplicado)

    # Injeta 1 evento invalido propositalmente (temperatura nao numerica e umidade ausente)
    evento_invalido = {
        "event_id": str(uuid.uuid4()),
        "device_id": DEVICE_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperatura_c": "erro_leitura_sensor",
        # campo umidade_pct omitido propositalmente
    }
    eventos.insert(5, evento_invalido)

    return eventos


if __name__ == "__main__":
    for idx, evento in enumerate(gerar_lote_com_anomalias(5), start=1):
        print(json.dumps(evento, ensure_ascii=False), flush=True)
        if idx < 7:
            time.sleep(0.2)
