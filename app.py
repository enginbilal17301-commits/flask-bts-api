from flask import Flask, request, jsonify, render_template, g
from flask_cors import CORS
import sqlite3
import jwt
import logging
from datetime import datetime, timedelta
from functools import wraps
import bcrypt

app = Flask(__name__)
CORS(app)
app.config['SECRET_KEY'] = 'day6-super-secret-key-12345'

# ========== LOGGING SETUP ==========
logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# ========== DATABASE SETUP ==========
DATABASE = 'database.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        ''')
        db.execute('''
            CREATE TABLE IF NOT EXISTS sites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                site_name TEXT NOT NULL,
                url TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, site_name)
            )
        ''')
        db.commit()
        app.logger.info("Database initialized with users and sites tables")

# ========== JWT DECORATOR ==========
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(" ")[1]
            except IndexError:
                return jsonify({"error": "Bearer token malformed"}), 401
        if not token:
            return jsonify({"error": "Token is missing"}), 401
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user = data['user']
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token has expired"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Token is invalid"}), 401
        return f(current_user, *args, **kwargs)
    return decorated

# ========== ERROR HANDLERS ==========
@app.errorhandler(404)
def not_found(error):
    app.logger.warning(f"404 Error: {request.url}")
    return jsonify({
        "error": "Not Found",
        "message": "The requested URL was not found on the server"
    }), 404

@app.errorhandler(500)
def internal_error(error):
    app.logger.error(f"500 Error: {str(error)}")
    return jsonify({
        "error": "Internal Server Error",
        "message": "Something went wrong on our end"
    }), 500

# ========== FRONTEND ROUTES ==========
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

# ========== API ROUTES ==========
@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400

    conn = get_db()
    cursor = conn.cursor()

    try:
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        cursor.execute('INSERT INTO users (username, password) VALUES (?,?)',
                      (username, hashed))
        conn.commit()
        app.logger.info(f'New user registered: {username}')
        return jsonify({'message': 'User registered successfully'}), 201
    except sqlite3.IntegrityError:
        app.logger.warning(f'Registration failed - username exists: {username}')
        return jsonify({'error': 'Username already exists'}), 400

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username =?', (username,))
    user = cursor.fetchone()

    if user and bcrypt.checkpw(password.encode('utf-8'), user['password']):
        token = jwt.encode({
            'user': user['username'],
            'exp': datetime.utcnow() + timedelta(hours=24)
        }, app.config['SECRET_KEY'], algorithm='HS256')

        app.logger.info(f'User logged in: {username}')
        return jsonify({'token': token, 'message': 'Login successful'})

    app.logger.warning(f'Failed login attempt: {username}')
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/sites', methods=['GET'])
@token_required
def get_sites(current_user):
    db = get_db()
    user = db.execute("SELECT id FROM users WHERE username =?", (current_user,)).fetchone()

    if not user:
        return jsonify({'error': 'User not found'}), 404

    sites = db.execute(
        "SELECT id, site_name as name, url FROM sites WHERE user_id =? ORDER BY id DESC",
        (user['id'],)
    ).fetchall()

    # Frontend ko array chahiye
    sites_list = [{'id': row['id'], 'name': row['name'], 'url': row['url']} for row in sites]

    app.logger.info(f"User {current_user} fetched {len(sites_list)} sites")
    return jsonify({'sites': sites_list})

@app.route('/sites', methods=['POST'])
@token_required
def add_site(current_user):
    data = request.get_json()

    if not data or 'name' not in data or 'url' not in data:
        return jsonify({"error": "name and url required"}), 400

    db = get_db()
    user = db.execute("SELECT id FROM users WHERE username =?", (current_user,)).fetchone()

    try:
        db.execute("INSERT INTO sites (user_id, site_name, url) VALUES (?,?,?)",
                   (user['id'], data['name'], data['url']))
        db.commit()
        app.logger.info(f"User {current_user} added site: {data['name']}")
        return jsonify({"message": "Site added successfully"}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Site already exists"}), 409

@app.route('/sites/<int:site_id>', methods=['DELETE'])
@token_required
def delete_site(current_user, site_id):
    db = get_db()
    user = db.execute("SELECT id FROM users WHERE username =?", (current_user,)).fetchone()

    cursor = db.execute("DELETE FROM sites WHERE user_id =? AND id =?", (user['id'], site_id))
    db.commit()

    if cursor.rowcount == 0:
        return jsonify({"error": "Site not found"}), 404

    app.logger.info(f"User {current_user} deleted site id: {site_id}")
    return jsonify({"message": "Site deleted successfully"}), 200

@app.route('/sites/<int:site_id>', methods=['PUT'])
@token_required
def update_site(current_user, site_id):
    data = request.get_json()
    if not data or 'name' not in data or 'url' not in data:
        return jsonify({"error": "name and url required"}), 400

    db = get_db()
    user = db.execute("SELECT id FROM users WHERE username =?", (current_user,)).fetchone()

    cursor = db.execute(
        "UPDATE sites SET site_name =?, url =? WHERE user_id =? AND id =?",
        (data['name'], data['url'], user['id'], site_id)
    )
    db.commit()

    if cursor.rowcount == 0:
        return jsonify({"error": "Site not found"}), 404

    app.logger.info(f"User {current_user} updated site id {site_id}")
    return jsonify({"message": "Site updated successfully"}), 200

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)