"""Run the frontend on its own with sample data: python preview.py"""
from flask import Flask

from integration import create_blueprint

app = Flask(__name__, static_folder=None)
app.register_blueprint(create_blueprint(demo=True))

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5002)
