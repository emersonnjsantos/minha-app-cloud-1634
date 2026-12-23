# Projeto Final Integrador — Computação em Nuvem (`aluno-1634`)

Arquitetura completa ponta a ponta de ingestão IoT, processamento idempotente com Dead-Letter Queue (DLQ), containerização segura (não-root), integração contínua (CI) e disponibilização via API REST stateless.

## Identificação
- **Aluno ID:** `aluno-1634`
- **Device ID:** `sensor-1634`
- **Imagem Docker (versionada, sem `:latest`):** `minha-app-cloud:1634-v3`
- **Contêiner da API:** `api-1634`

## Estrutura do Repositório
- `app.py` — API REST stateless em Flask (`/health`, `PUT /itens/<item_id>`, `/resumo`, `/dlq`).
- `simulador_iot.py` — simulador de telemetria IoT (`sensor-1634`) que emite 5 eventos válidos, 1 duplicado (mesmo `event_id`) e 1 inválido.
- `consumidor.py` — consumidor idempotente com validação de schema, isolamento em DLQ (`dlq_1634.jsonl`) e emissão de `ACK` **somente após persistência**.
- `test_app.py` — testes automatizados com `pytest` cobrindo `/health`, validação HTTP 400, idempotência, ACK e DLQ.
- `.github/workflows/ci.yml` — pipeline de CI no GitHub Actions.
- `Dockerfile` — imagem `python:3.12-slim` otimizada com cache de camadas e usuário não-root (`appuser`).
- `.dockerignore` e `.gitignore` — exclusão de arquivos desnecessários e prevenção de vazamento de credenciais/`.env`.
- `docker-compose.yml` — orquestração ponta a ponta (`simulador` → `consumidor` → `api`).

## Como Executar com Docker Compose
```bash
mkdir -p data && chmod 777 data
docker compose up --build -d
curl -v http://localhost:8080/health
curl -v http://localhost:8080/resumo
docker exec api-1634 whoami
```

## Endpoints da API
| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/health` | Healthcheck retornando `{"status": "ok", "aluno_id": "aluno-1634"}` (HTTP 200) |
| `PUT` | `/itens/<item_id>` | Upsert idempotente; retorna HTTP 400 quando falta `nome` |
| `GET` | `/resumo` | Resumo consolidado (camada Gold) do pipeline IoT |
| `GET` | `/dlq` | Eventos inválidos isolados na Dead-Letter Queue |

## Segurança
Nenhuma chave, token, senha ou arquivo `.env` está versionado neste repositório. Apenas dados simulados são utilizados.
