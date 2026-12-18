from app import app


def test_health_aluno_1634():
    client = app.test_client()
    resp = client.get("/health")
    assert resp.status_code == 200
    dados = resp.get_json()
    assert dados["status"] == "ok"
    # Falha proposital para o Lab 2: esperando aluno-0000 em vez de aluno-1634
    assert dados["aluno_id"] == "aluno-0000"


def test_put_item_valido():
    client = app.test_client()
    resp = client.put("/itens/1", json={"nome": "Sensor-A"})
    assert resp.status_code == 200
    assert resp.get_json() == {"id": "1", "nome": "Sensor-A"}


def test_put_item_sem_nome_retorna_400():
    client = app.test_client()
    resp = client.put("/itens/2", json={"tipo": "temperatura"})
    assert resp.status_code == 400
    assert "erro" in resp.get_json()
