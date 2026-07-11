from flask import Blueprint, render_template, redirect
from app.middleware.auth import ui_login_required

ui_bp = Blueprint('ui', __name__)

@ui_bp.route('/')
@ui_login_required
def home():
    return render_template("index.html")

@ui_bp.route('/login')
def login():
    return render_template("login.html")

@ui_bp.route('/signup')
def signup():
    return render_template("signup.html")
