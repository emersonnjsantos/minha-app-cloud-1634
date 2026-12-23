# Arquivo: consumidor.py
# Consumidor idempotente com Dead-Letter Queue (DLQ) - aluno-1634
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ALUNO_ID = "aluno-1634"
DEVICE_ID = "sensor-1634"
CAMPOS_OBRIGATORIOS = ("event_id", "device_id", "timestamp", "temperatura_c", "umidade_pct")
TEMP_ALERTA_C = 35.0


def validar_evento(evento):
    if not isinstance(evento, dict):
        return False, "payload nao e um objeto JSON"
    faltando = [c for c in CAMPOS_OBRIGATORIOS if c not in evento]
    if faltando:
        return False, f"campos obrigatorios ausentes: {', '.join(faltando)}"
    if not isinstance(evento["temperatura_c"], (int, float)) or isinstance(evento["temperatura_c"], bool):
        return False, "temperatura_c deve ser numerica"
    if not isinstance(evento["umidade_pct"], (int, float)) or isinstance(evento["umidade_pct"], bool):
        return False, "umidade_pct deve ser numerica"
    if not (-50.0 <= evento["temperatura_c"] <= 100.0):
        return False, "temperatura_c fora da faixa valida (-50 a 100)"
    if not (0.0 <= evento["umidade_pct"] <= 100.0):
        return False, "umidade_pct fora da faixa valida (0 a 100)"
    return True, None


def processar_pipeline(arquivo_entrada, dir_saida):
    dir_saida = Path(dir_saida)
    dir_saida.mkdir(parents=True, exist_ok=True)

    arquivo_processados = dir_saida / "processados_1634.jsonl"
    arquivo_dlq = dir_saida / "dlq_1634.jsonl"
    arquivo_resumo = dir_saida / "resumo_1634.json"

    vistos = set()
    processados = []
    duplicados_ignorados = []
    dlq_itens = []
    acks_emitidos = 0
    total_recebidos = 0

    def persistir_linha(caminho, registro):
        with caminho.open("a", encoding="utf-8") as f:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
            f.flush()

    # Limpa saidas anteriores desta execucao de lote para manter consistencia
    arquivo_processados.write_text("", encoding="utf-8")
    arquivo_dlq.write_text("", encoding="utf-8")

    linhas = Path(arquivo_entrada).read_text(encoding="utf-8").splitlines()
    for num_linha, linha in enumerate(linhas, start=1):
        linha = linha.strip()
        if not linha:
            continue
        total_recebidos += 1

        try:
            evento = json.loads(linha)
        except json.JSONDecodeError as exc:
            motivo = f"JSON malformado: {exc}"
            registro_dlq = {
                "linha": num_linha,
                "motivo": motivo,
                "payload_bruto": linha,
                "isolado_em": datetime.now(timezone.utc).isoformat(),
            }
            dlq_itens.append(registro_dlq)
            persistir_linha(arquivo_dlq, registro_dlq)
            acks_emitidos += 1
            print(f"[DLQ][linha {num_linha}] Evento invalido isolado -> {motivo}")
            print(f"[ACK][linha {num_linha}] Confirmado apos isolamento na DLQ")
            continue

        valido, motivo = validar_evento(evento)
        if not valido:
            registro_dlq = {
                "linha": num_linha,
                "event_id": evento.get("event_id"),
                "device_id": evento.get("device_id"),
                "motivo": motivo,
                "payload_bruto": evento,
                "isolado_em": datetime.now(timezone.utc).isoformat(),
            }
            dlq_itens.append(registro_dlq)
            persistir_linha(arquivo_dlq, registro_dlq)
            acks_emitidos += 1
            print(
                f"[DLQ][linha {num_linha}] event_id={evento.get('event_id')} "
                f"INVALIDO isolado -> {motivo}"
            )
            print(
                f"[ACK][linha {num_linha}] event_id={evento.get('event_id')} "
                f"confirmado apos gravacao na DLQ"
            )
            continue

        event_id = evento["event_id"]
        if event_id in vistos:
            duplicados_ignorados.append(event_id)
            acks_emitidos += 1
            print(
                f"[DUPLICADO IGNORADO][linha {num_linha}] event_id={event_id} "
                f"ja processado anteriormente (idempotencia mantida)"
            )
            print(
                f"[ACK][linha {num_linha}] event_id={event_id} "
                f"confirmado sem reprocessar (duplicado descartado)"
            )
            continue

        vistos.add(event_id)
        alerta = evento["temperatura_c"] > TEMP_ALERTA_C
        evento_proc = dict(evento)
        evento_proc["alerta_temperatura_alta"] = alerta
        processados.append(evento_proc)
        # Regra de confiabilidade: ACK somente DEPOIS de persistir o evento processado
        persistir_linha(arquivo_processados, evento_proc)
        acks_emitidos += 1
        tag_alerta = " | ALERTA_TEMP_ALTA" if alerta else ""
        print(
            f"[PROCESSADO][linha {num_linha}] event_id={event_id} "
            f"device_id={evento['device_id']} temp={evento['temperatura_c']}C "
            f"umid={evento['umidade_pct']}%{tag_alerta}"
        )
        print(
            f"[ACK][linha {num_linha}] event_id={event_id} "
            f"confirmado APOS persistencia em processados_1634.jsonl"
        )

    temps = [e["temperatura_c"] for e in processados]
    umids = [e["umidade_pct"] for e in processados]
    alertas = sum(1 for e in processados if e["alerta_temperatura_alta"])

    resumo = {
        "aluno_id": ALUNO_ID,
        "device_id": DEVICE_ID,
        "total_recebidos": total_recebidos,
        "total_processados_unicos": len(processados),
        "total_duplicados_ignorados": len(duplicados_ignorados),
        "total_invalidos_dlq": len(dlq_itens),
        "acks_emitidos": acks_emitidos,
        "temperatura_media_c": round(sum(temps) / len(temps), 2) if temps else None,
        "temperatura_min_c": min(temps) if temps else None,
        "temperatura_max_c": max(temps) if temps else None,
        "umidade_media_pct": round(sum(umids) / len(umids), 2) if umids else None,
        "alertas_temperatura_alta": alertas,
        "event_ids_processados": [e["event_id"] for e in processados],
        "event_ids_duplicados_ignorados": duplicados_ignorados,
        "dlq_itens": dlq_itens,
        "atualizado_em": datetime.now(timezone.utc).isoformat(),
    }

    arquivo_resumo.write_text(
        json.dumps(resumo, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(
        f"[RESUMO FINAL] recebidos={resumo['total_recebidos']} | "
        f"processados_unicos={resumo['total_processados_unicos']} | "
        f"duplicados_ignorados={resumo['total_duplicados_ignorados']} | "
        f"invalidos_dlq={resumo['total_invalidos_dlq']} | "
        f"acks_emitidos={resumo['acks_emitidos']} | "
        f"temp_media={resumo['temperatura_media_c']}C | "
        f"umid_media={resumo['umidade_media_pct']}% | "
        f"alertas={resumo['alertas_temperatura_alta']}"
    )
    return resumo


if __name__ == "__main__":
    data_dir = os.environ.get("DATA_DIR", "data")
    entrada = os.path.join(data_dir, "ingestao_bruta_1634.jsonl")
    processar_pipeline(entrada, data_dir)
