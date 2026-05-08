from flask import Flask, request, jsonify
import json
import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

SITES_FILE = "sites.json"
USERS_FILE = "users.json"

# ========== Helper Functions ==========
def load_sites():
    if os.path.exists(SITES_FILE):
        with open(SITES_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_sites(sites_data):
    with open(SITES_FILE, 'w') as f:
        json.dump(sites_data, f, indent=2)

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_users(users_data):
    with open(USERS_FILE, 'w') as f:
        json.dump(users_data, f, indent=2)

# ========== Project 1: BTS Sites API ==========
@app.route('/')
def home():
    return jsonify({
        "message": "BTS + User Auth API",
        "version": "2.0",
        "projects": ["Site Health Monitor", "User Login System"]
    })

@app.route('/sites', methods=['GET'])
def get_all_sites():
    sites = load_sites()
    return jsonify({"total": len(sites), "sites": sites}), 200

@app.route('/site/<string:city>', methods=['GET'])
def get_site(city):
    sites = load_sites()
    if city in sites:
        return jsonify({"city": city, "status": sites[city]}), 200
    return jsonify({"error": f"City '{city}' not found"}), 404

@app.route('/site', methods=['POST'])
def add_site():
    data = request.get_json()
    if not data or 'city' not in data or 'status' not in data:
        return jsonify({"error": "city and status required"}), 400

    sites = load_sites()
    city = data['city']

    if city in sites:
        return jsonify({"error": f"City '{city}' already exists"}), 409

    sites[city] = data['status']
    save_sites(sites)
    return jsonify({"message": f"Site {city} added", "status": data['status']}), 201

@app.route('/site/<string:city>', methods=['PUT'])
def update_site(city):
    data = request.get_json()
    sites = load_sites()

    if city not in sites:
        return jsonify({"error": f"City '{city}' not found"}), 404

    if not data or 'status' not in data:
        return jsonify({"error": "status field required"}), 400

    sites[city] = data['status']
    save_sites(sites)
    return jsonify({"message": f"Site {city} updated", "status": data['status']}), 200

@app.route('/site/<string:city>', methods=['DELETE'])
def delete_site(city):
    sites = load_sites()
    if city not in sites:
        return jsonify({"error": f"City '{city}' not found"}), 404

    deleted_status = sites.pop(city)
    save_sites(sites)
    return jsonify({"message": f"Site {city} deleted", "deleted_data": {city: deleted_status}}), 200

# ========== Project 2: User Auth API ==========
@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()

    if not data or 'username' not in data or 'password' not in data:
        return jsonify({"error": "username and password required"}), 400

    username = data['username']
    password = data['password']

    users = load_users()

    if username in users:
        return jsonify({"error": f"User '{username}' already exists"}), 409

    # Password hash karo - kabhi plain password save nahi karte
    hashed_password = generate_password_hash(password)

    users[username] = {
        "password": hashed_password
    }
    save_users(users)

    return jsonify({"message": f"User {username} registered successfully"}), 201

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()

    if not data or 'username' not in data or 'password' not in data:
        return jsonify({"error": "username and password required"}), 400

    username = data['username']
    password = data['password']

    users = load_users()

    if username not in users:
        return jsonify({"error": "Invalid username or password"}), 401

    # Hashed password check karo
    if check_password_hash(users[username]['password'], password):
        return jsonify({"message": "Login successful", "user": username}), 200
    else:
        return jsonify({"error": "Invalid username or password"}), 401

if __name__ == '__main__':
    app.run(debug=True, port=5000)
    