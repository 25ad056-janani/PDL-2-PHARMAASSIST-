"""Standalone development/testing entry point."""
from flask import Flask, render_template
import config
from database import init_db
from routes.api import bp

def create_app(db_path=config.DB_PATH, seed=True):
    app = Flask(__name__)
    app.config["PA_DB_PATH"] = db_path
    init_db(db_path, seed)
    app.register_blueprint(bp)
    app.get("/")(lambda: render_template("index.html"))
    return app

if __name__ == "__main__":
    create_app().run(port=5001)
