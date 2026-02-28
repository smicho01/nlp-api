from dotenv import load_dotenv
load_dotenv()

# ── Set ROOT logger FIRST, before any imports that create loggers ──
import logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# Suppress noisy third-party loggers
logging.getLogger('werkzeug').setLevel(logging.WARNING)
logging.getLogger('transformers').setLevel(logging.WARNING)
logging.getLogger('httpcore').setLevel(logging.WARNING)
logging.getLogger('httpx').setLevel(logging.WARNING)

from flask import Flask, request, jsonify
from functools import wraps
import os
from flask_cors import CORS
import transformers
transformers.logging.set_verbosity_error()

import apputils as au


app = Flask(__name__)
CORS(app)

# Suppress noisy third-party loggers
logging.getLogger('werkzeug').setLevel(logging.WARNING)
logging.getLogger('transformers').setLevel(logging.WARNING)

API_TOKEN = os.getenv("API_TOKEN", "my_secure_api_token")
DEFAULT_LIMIT = int(os.getenv("SEARCH_LIMITS_COUNT", "5"))

logger = logging.getLogger(__name__)
logger.info("App initialized — logging is active")


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("x-access-tokens")
        if not token or token != API_TOKEN:
            return jsonify({"message": "Token is missing or invalid"}), 401
        return f(*args, **kwargs)

    return decorated


@app.route("/healthcheck", methods=["GET"])
def healthcheck():
    return jsonify({"status": "OK"}), 200


@app.route("/embedding", methods=["POST"])
@token_required
def create_embedding():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")

    try:
        embedding = au.generate_embedding(text)
    except Exception as exc:
        logger.exception("Embedding generation failed")
        return jsonify({"error": str(exc)}), 502

    return jsonify({"embedding": embedding}), 201


@app.route("/embedding/mongostore", methods=["POST"])
@token_required
def create_embedding_store():
    # Kept endpoint name for backward-compatibility; it stores in Postgres now.
    data = request.get_json(silent=True) or {}
    question_id = str(data.get("questionId", "")).strip()
    question = str(data.get("question", "")).strip()

    if not question_id or not question:
        return jsonify({"error": "questionId and question are required"}), 400

    try:
        question_embedding = au.generate_embedding(question)
        au.pg_insert_question(question_id, question, question_embedding)
    except Exception as exc:
        logger.exception("Insert failed")
        return jsonify({"error": str(exc)}), 502

    return jsonify(
        {
            "questionId": question_id,
            "question": question,
            "question_embedding": question_embedding,
        }
    ), 201


@app.route("/embedding/search", methods=["POST"])
@token_required
def search_embedding_store():
    data = request.get_json(silent=True) or {}
    question = str(data.get("question", "")).strip()
    limit = request.args.get("limit", default=DEFAULT_LIMIT, type=int)

    if not question:
        return jsonify({"error": "question is required"}), 400

    try:
        query_embedding = au.generate_embedding(question)
        results = au.pg_search_similar_questions(query_embedding, limit)
    except Exception as exc:
        logger.exception("Search failed")
        return jsonify({"error": str(exc)}), 502

    return jsonify(results), 200


@app.route("/validatetext", methods=["POST"])
@token_required
def check_if_text_is_english():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", ""))
    check_toxicity = data.get("check_toxicity")  # None if not provided
    return jsonify({"valid": au.check_text(text, check_toxicity=check_toxicity)}), 200


@app.route("/toxicity", methods=["POST"])
@token_required
def check_text_toxicity():
    data = request.get_json(silent=True) or {}
    score = au.get_text_toxicity_score(str(data.get("text", "")))
    return jsonify({"score": score}), 201


@app.route("/validate/question", methods=["POST"])
@token_required
def validate_question():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", ""))
    body = str(data.get("body", ""))

    valid_english_title = au.check_text(title)
    valid_english_body = au.check_text(body)

    toxicity_score_title = au.get_text_toxicity_score(title)
    toxicity_score_body = au.get_text_toxicity_score(body)

    return jsonify(
        {
            "valid_english_title": valid_english_title,
            "valid_english_body": valid_english_body,
            "toxicity_score_title": toxicity_score_title,
            "toxicity_score_body": toxicity_score_body,
        }
    ), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9050, debug=True)
