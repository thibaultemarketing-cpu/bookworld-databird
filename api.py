"""
api.py - API REST Bookworld
Expose les donnees de la base finale via des endpoints HTTP.

Authentification par token (header Authorization: Bearer <token>).

Endpoints :
    GET /health             -> Statut de l'API (sans authentification)
    GET /sales-by-country   -> Agregation des ventes par pays (avec token)

Usage :
    python api.py
"""

import sqlite3
from functools import wraps
from flask import Flask, jsonify, request

app = Flask(__name__)

# Token d'authentification (en production, utiliser une variable d'environnement)
API_TOKEN = "bookworld-secret-2025"
DB_PATH = "bookworld_final.db"


# =============================================================================
# Authentification
# =============================================================================

def token_required(f):
    """Decorateur qui verifie le token dans le header Authorization."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")

        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Token manquant. Utilisez: Authorization: Bearer <token>"}), 401

        token = auth_header.split("Bearer ")[1]
        if token != API_TOKEN:
            return jsonify({"error": "Token invalide"}), 401

        return f(*args, **kwargs)
    return decorated


# =============================================================================
# Endpoints
# =============================================================================

@app.route("/health", methods=["GET"])
def health():
    """Verifie que l'API fonctionne et que la base est accessible."""
    try:
        conn = sqlite3.connect(DB_PATH)
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        conn.close()
        return jsonify({
            "status": "ok",
            "database": DB_PATH,
            "tables": [t[0] for t in tables]
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/sales-by-country", methods=["GET"])
@token_required
def sales_by_country():
    """Renvoie l'agregation des ventes par pays."""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM sales_by_country ORDER BY total_revenue_eur DESC").fetchall()
        conn.close()

        data = [dict(row) for row in rows]
        return jsonify({
            "count": len(data),
            "data": data
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# =============================================================================
# Lancement
# =============================================================================

if __name__ == "__main__":
    print("=" * 50)
    print("  API Bookworld")
    print("=" * 50)
    print(f"Base de donnees : {DB_PATH}")
    print(f"Token : {API_TOKEN}")
    print()
    print("Endpoints :")
    print("  GET /health            (sans token)")
    print("  GET /sales-by-country  (avec token)")
    print()
    print("Exemple :")
    print(f'  curl http://localhost:5000/health')
    print(f'  curl -H "Authorization: Bearer {API_TOKEN}" http://localhost:5000/sales-by-country')
    print("=" * 50)

    # host="0.0.0.0" rend l'API accessible depuis d'autres machines du reseau
    # host="127.0.0.1" (par defaut) la limite a cette machine uniquement
    app.run(debug=True, port=5000, host="0.0.0.0")
