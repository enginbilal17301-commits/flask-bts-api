from flask import Flask
app = Flask(__name__)

@app.route("/")
def home():
    return {"msg": "Backend started", "status": "Job ready"}

@app.route("/site/<name>")
def site_status(name):
    return {"site": name, "status": "UP", "tech": "I am Backend Dev now"}

if __name__ == "__main__":
    app.run(debug=True)