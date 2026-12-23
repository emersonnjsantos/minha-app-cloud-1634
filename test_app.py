import json

import app as app_module
from consumidor import processar_pipeline
from simulador_iot import DEVICE_ID, gerar_lote_com_anomalias


def test_health_aluno_1634():
    client = app_module.app.test_client()
    resp = client.get("/health")
    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["status"] == "ok"
    assert dados["aluno_id"] == "aluno-1634"


def test_put_item_valido():
    client = app_module.app.test_client()
    resp = client.put("/itens/1", json={"nome": "Sensor-A"})
    assert resp.status_code == 200
    assert resp.get_json() == {"id": "1", "nome": "Sensor-A"}


def test_put_item_sem_nome_retorna_400():
    client = app_module.app.test_client()
    resp = client.put("/itens/2", json={"tipo": "temperatura"})
    assert resp.status_code == 400
    assert "erro" in resp.get_json()


def test_pipeline_iot_idempotente_e_dlq(tmp_path, monkeypatch):
    assert DEVICE_ID == "sensor-1634"
    eventos = gerar_lote_com_anomalias(5)
    assert len(eventos) == 7

    entrada = tmp_path / "ingestao_bruta_1634.jsonl"
    entrada.write_text("\n".join(json.dumps(e) for e in eventos) + "\n", encoding="utf-8")

    resumo = processar_pipeline(entrada, tmp_path)
    assert resumo["device_id"] == "sensor-1634"
    assert resumo["total_recebidos"] == 7
    assert resumo["total_processados_unicos"] == 5
    assert resumo["total_duplicados_ignorados"] == 1
    assert resumo["total_invalidos_dlq"] == 1
    assert resumo["acks_emitidos"] == 7

    monkeypatch.setattr(app_module, "DATA_DIR", tmp_path)
    client = app_module.app.test_client()
    resp_resumo = client.get("/resumo")
    assert resp_resumo.status_code == 200
    assert resp_resumo.get_json()["total_processados_unicos"] == 5

    resp_dlq = client.get("/dlq")
    assert resp_dlq.status_code == 200
    assert resp_dlq.get_json()["total"] == 1
