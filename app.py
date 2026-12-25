import json
import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, PyMongoError, ServerSelectionTimeoutError

load_dotenv()

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "items.json"

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME", "flask_app_db")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "submissions")

collection = None
if MONGO_URI:
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")
        collection = client[DB_NAME][COLLECTION_NAME]
    except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
        app.logger.error(f"MongoDB Atlas connection failed: {exc}")


def load_items_from_file(file_path: Path) -> list:
    with file_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("JSON root must be a list.")
    return data


@app.route("/api", methods=["GET"])
def api_items():
    """Task 1: Return JSON list from backend file."""
    try:
        items = load_items_from_file(DATA_FILE)
        return jsonify(items), 200
    except FileNotFoundError:
        return jsonify({"error": "Backend data file not found."}), 404
    except (json.JSONDecodeError, ValueError) as exc:
        app.logger.error(f"Invalid JSON in {DATA_FILE}: {exc}")
        return jsonify({"error": "Backend data file is invalid."}), 500
    except OSError as exc:
        app.logger.error(f"Error reading {DATA_FILE}: {exc}")
        return jsonify({"error": "Unable to read backend data file."}), 500


@app.route("/", methods=["GET"])
def index():
    """Task 2: Render frontend form."""
    return render_template("index.html")


@app.route("/success", methods=["GET"])
def success():
    """Task 2: Confirmation page after successful submission."""
    doc_id = request.args.get("id", "")
    return render_template("success.html", doc_id=doc_id)


@app.route("/api/submit", methods=["POST"])
def submit_form():
    """Task 2: Validate and store form submission in MongoDB Atlas."""
    if collection is None:
        return jsonify({"success": False, "error": "MongoDB Atlas is unavailable."}), 503

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"success": False, "error": "Request body must be valid JSON."}), 400

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()
    message = str(data.get("message", "")).strip()

    if not name or not email or not message:
        return jsonify({"success": False, "error": "Name, email, and message are required."}), 400

    if "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({"success": False, "error": "Enter a valid email address."}), 400

    document = {
        "name": name,
        "email": email,
        "message": message,
        "created_at": datetime.now(timezone.utc),
    }

    try:
        result = collection.insert_one(document)
        return jsonify({"success": True, "id": str(result.inserted_id)}), 201
    except PyMongoError as exc:
        app.logger.error(f"Insert failed: {exc}")
        return jsonify({"success": False, "error": "Failed to save data to MongoDB Atlas."}), 500

@app.route("/submittodoitem", methods=["POST"])
def submit_todo_item():
    data = request.get_json(silent=True) or request.form
    item_name = (data.get("itemName") or "").strip()
    item_description = (data.get("itemDescription") or "").strip()

    if not item_name or not item_description:
        return jsonify({"error": "itemName and itemDescription are required"}), 400

    doc = {
        "itemName": item_name,
        "itemDescription": item_description,
    }
    result = todo_collection.insert_one(doc)
    return jsonify({"status": "saved", "id": str(result.inserted_id)}), 201


if __name__ == "__main__":
    app.run(debug=True)
