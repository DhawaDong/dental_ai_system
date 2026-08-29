from flask import Blueprint, render_template, current_app
from db import close_db

main_bp = Blueprint("main", __name__)


@main_bp.teardown_app_request
def _close_db(exception=None):
    close_db()


@main_bp.route("/")
def home():
    return render_template("index.html")


@main_bp.route("/about")
def about():
    return render_template("about.html")
