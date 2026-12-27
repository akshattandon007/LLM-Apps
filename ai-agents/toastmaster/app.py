"""ToastMaster — AI Speech Critique & Rewrite Tool
Flask web app. One route: POST /critique returns JSON.
One page: GET / serves the web UI.
"""

import os

from flask import Flask, jsonify, render_template, request
from speech_critic import critique_speech

app = Flask(__name__)


@app.route("/")
def index():
    """Serve the single-page web UI."""
    return render_template("index.html")


@app.route("/critique", methods=["POST"])
def critique():
    """Accept speech text + optional occasion.
    Returns JSON critique.
    """
    data = request.get_json(force=True)
    speech_text = data.get("speech", "").strip()
    occasion = data.get("occasion", "").strip() or None

    if not speech_text:
        return jsonify({"error": "No speech text provided"}), 400

    if len(speech_text) < 20:
        return jsonify(
            {"error": "Speech too short — write at least 20 characters"}
        ), 400

    result = critique_speech(speech_text, occasion)
    return jsonify(result)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))  # noqa: PLW1508  # nosec
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
