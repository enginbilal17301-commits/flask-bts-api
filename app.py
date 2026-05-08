from flask import Flask, request, jsonify
import json
import os

app = Flask(__name__)
DATA_FILE = "sites.json"

if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w") as f:
        json.dump({"Karachi": "Up", "Lahore": "Down", "Islamabad": "Up"}, f)

def load_sites():
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_sites(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

@app.route("/")
def home():
    return jsonify({
        "message": "BTS Site Health Monitor API",
        "status": "running",
        "endpoints": {
            "GET /": "API info",
            "GET /sites": "List all sites",
            "GET /site/<city>": "Get site status",
            "POST /site": "Add new site",
            "PUT /site/<city>": "Update site status",
            "DELETE /site/<city>": "Delete site"
        }
    })

@app.route("/sites", methods=["GET"])
def get_all_sites():
    sites = load_sites()
    return jsonify({"total": len(sites), "sites": sites})

@app.route("/site/<city>", methods=["GET"])
def get_site_status(city):
    sites = load_sites()
    if city not in sites:
        return jsonify({"error": f"Site {city} not found"}), 404
    return jsonify({"city": city, "status": sites[city]})

@app.route("/site", methods=["POST"])
def add_site():
    data = request.get_json()
    city = data.get("city")
    status = data.get("status")
    if not city or not status:
        return jsonify({"error": "city and status required"}), 400
    sites = load_sites()
    if city in sites:
        return jsonify({"error": f"Site {city} already exists"}), 409
    sites[city] = status
    save_sites(sites)
    return jsonify({"message": f"Site {city} added", "data": sites[city]}), 201

@app.route("/site/<city>", methods=["PUT"])
def update_site(city):
    data = request.get_json()
    new_status = data.get("status")
    if not new_status:
        return jsonify({"error": "status required"}), 400
    sites = load_sites()
    if city not in sites:
        return jsonify({"error": f"Site {city} not found"}), 404
    sites[city] = new_status
    save_sites(sites)
    return jsonify({"message": f"Site {city} updated", "city": city, "status": new_status})

@app.route("/site/<city>", methods=["DELETE"])
def delete_site(city):
    sites = load_sites()
    if city not in sites:
        return jsonify({"error": f"Site {city} not found"}), 404
    deleted_status = sites.pop(city)
    save_sites(sites)
    return jsonify({"message": f"Site {city} deleted", "deleted_data": {city: deleted_status}})

if __name__ == "__main__":
    app.run(debug=True)