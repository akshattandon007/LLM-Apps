"""recipetwist — Flask web app. Give it a classic dish and a target cuisine,
it remixes the recipe into a fusion masterpiece.
"""

from __future__ import annotations

import os
import secrets

from flask import Flask, jsonify, render_template, request
from twister import Twister

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", secrets.token_hex(32))

# Initialise the twister orchestrator
twister = Twister()


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.route("/")
def index():
    """Landing page: search + remix UI."""
    cuisines = twister.get_cuisines()
    return render_template(
        "index.html", cuisines=cuisines, llm_available=twister.llm.available
    )


@app.route("/api/search")
def api_search():
    """Search for dishes by name.  GET /api/search?q=chicken"""
    query = request.args.get("q", "").strip()
    if not query or len(query) < 2:
        return jsonify({"error": "Query must be at least 2 characters"}), 400
    dishes = twister.search_dishes(query)
    results = [
        {
            "name": d.name,
            "area": d.area,
            "category": d.category,
            "thumbnail": d.thumbnail,
        }
        for d in dishes
    ]
    return jsonify({"results": results, "count": len(results)})


@app.route("/api/remix", methods=["POST"])
def api_remix():
    """Remix a dish into a target cuisine.
    POST /api/remix  {"dish": "Tacos", "cuisine": "Japanese"}
    """
    data = request.get_json(silent=True) or {}
    dish = (data.get("dish") or "").strip()
    cuisine = (data.get("cuisine") or "").strip()

    if not dish:
        return jsonify({"error": "Dish name is required"}), 400
    if not cuisine:
        return jsonify({"error": "Target cuisine is required"}), 400

    result = twister.remix_by_name(dish, cuisine)
    if result is None:
        return jsonify({"error": f"Could not find dish '{dish}' in the database"}), 404

    return jsonify(result.to_dict())


@app.route("/api/remix-random", methods=["POST"])
def api_remix_random():
    """Fetch a random dish and remix it.
    POST /api/remix-random  {"cuisine": "Indian"}
    """
    data = request.get_json(silent=True) or {}
    cuisine = (data.get("cuisine") or "").strip()
    if not cuisine:
        return jsonify({"error": "Target cuisine is required"}), 400

    result = twister.remix_random(cuisine)
    if result is None:
        return jsonify({"error": "Could not fetch a random dish"}), 500

    return jsonify(result.to_dict())


@app.route("/api/cuisines")
def api_cuisines():
    """List available target cuisines."""
    return jsonify({"cuisines": twister.get_cuisines()})


@app.route("/health")
def health():
    """Health check endpoint."""
    return jsonify({"status": "ok", "llm_available": twister.llm.available})


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":  # nosec
    port = int(os.getenv("PORT", 8080))  # noqa: PLW1508
    debug = os.getenv("DEBUG", "").lower() in ("1", "true", "yes")
    app.run(host="0.0.0.0", port=port, debug=debug)
