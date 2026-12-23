import json
import os
from pathlib import Path

from flask import Flask, jsonify, request

app = Flask(__name__)

ITENS = {}
DATA_DIR = Path(os.environ.get("DATA_DIR", "data"))


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "aluno_id": "aluno-1634"}), 200


@app.route("/itens/<item_id>", methods=["PUT"])
def upsert_item(item_id):
    dados = request.get_json(silent=True) or {}
    if "nome" not in dados:
        return jsonify({"erro": "campo 'nome' obrigatorio"}), 400
    ITENS[item_id] = {"id": item_id, "nome": dados["nome"]}
    return jsonify(ITENS[item_id]), 200


@app.route("/resumo", methods=["GET"])
def resumo():
    arquivo_resumo = DATA_DIR / "resumo_1634.json"
    if not arquivo_resumo.exists():
        return jsonify({"erro": "resumo ainda nao processado", "aluno_id": "aluno-1634"}), 404
    dados = json.loads(arquivo_resumo.read_text(encoding="utf-8"))
    return jsonify(dados), 200


@app.route("/dlq", methods=["GET"])
def dlq():
    arquivo_dlq = DATA_DIR / "dlq_1634.jsonl"
    if not arquivo_dlq.exists():
        return jsonify({"aluno_id": "aluno-1634", "total": 0, "itens": []}), 200
    itens = [
        json.loads(linha)
        for linha in arquivo_dlq.read_text(encoding="utf-8").splitlines()
        if linha.strip()
    ]
    return jsonify({"aluno_id": "aluno-1634", "total": len(itens), "itens": itens}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
