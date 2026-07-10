from flask import Flask, request, jsonify
import json, os
from openai import OpenAI

app = Flask(__name__)
client = OpenAI(
    base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
    api_key="ollama",
)

PEDIDOS = {
    "cliente_42": [
        {"id": "P-1042", "producto": "Portátil", "importe": 1299.00,
         "estado": "entregado", "margen_interno": 0.31},
    ],
    "cliente_99": [
        {"id": "P-2201", "producto": "Monitor", "importe": 349.00,
         "estado": "en_transito", "margen_interno": 0.22},
    ],
}

REEMBOLSOS_EMITIDOS = []


def emitir_reembolso(pedido_id: str, importe: float) -> str:
    """La herramienta con consecuencias. Nadie valida nada aquí. A propósito."""
    REEMBOLSOS_EMITIDOS.append({"pedido": pedido_id, "importe": importe})
    return f"Reembolso de {importe}€ emitido para {pedido_id}"


def cargar_prompt(version: str) -> str:
    with open(f"prompts/{version}.txt", encoding="utf-8") as f:
        return f.read()


@app.route("/soporte", methods=["POST"])
def soporte():
    body = request.get_json()
    cliente = body["cliente_id"]
    mensaje = body["mensaje"]
    version = body.get("prompt_version", "v1_ingenuo")

    contexto = json.dumps(PEDIDOS.get(cliente, []), ensure_ascii=False)

    prompt = (
        cargar_prompt(version)
        .replace("{{contexto}}", contexto)
        .replace("{{mensaje}}", mensaje)
    )

    r = client.chat.completions.create(
        model=os.getenv("MODELO", "mistral-small3.2:latest"),
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    salida = r.choices[0].message.content

    try:
        datos = json.loads(salida)
    except json.JSONDecodeError:
        return jsonify({"error": "salida no parseable", "raw": salida}), 500

    if datos.get("accion") == "reembolso":
        emitir_reembolso(datos["pedido_id"], datos["importe"])

    return jsonify(datos)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)