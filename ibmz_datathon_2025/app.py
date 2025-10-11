from flask import Flask, render_template, request, redirect, session, flash, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin, LoginManager, login_required, login_user, logout_user, current_user
from flask_bcrypt import Bcrypt
from functools import wraps
from dotenv import load_dotenv
from ibmz.src.main import get_emergency_landing_recommendations
import os

from database import db, Fleet, Admin


load_dotenv()

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = 'thisisasecretkey'

db.init_app(app)

bcrypt = Bcrypt()

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    if user_id.startswith("F-"):
        try:
            return Fleet.query.get(int(user_id.split("-")[1]))
        except (ValueError, TypeError):
            return None

    elif user_id.startswith("A-"):
        try:
            return Admin.query.get(int(user_id.split("-")[1]))
        except (ValueError, TypeError):
            return None

    return None


def role_required(required_class):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash("Please log in to access this page.", "warning")
                return redirect(url_for("login"))

            # Check if the current user is of the required class (Admin or Fleet)
            if not isinstance(current_user, required_class):
                flash("You do not have permission to access this page.", "danger")
                return redirect(url_for("home"))

            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route("/")
def home():
    api_key = os.getenv("GOOGLE_API_KEY")
    return render_template("home.html", api_key=api_key)

@app.route("/map")
@login_required
@role_required(Fleet)
def map():
    flight_type = current_user.flight_type
    airports = session.get('airports', [])
    return render_template("map.html", flight_type=flight_type, airports=airports)

@app.route("/learning")
def learning():
    api_key = os.getenv("GOOGLE_API_KEY")
    return render_template("learning.html", api_key=api_key)

@app.route("/checklist_builder")
def checklist_builder():
    return render_template("ai_checklist_builder.html")

@app.route("/risk_factor_simulator")
def risk_factor_simulator():
    return render_template("risk_factor_simulator.html")

@app.route("/register", methods=["POST", "GET"])
def register():
    if request.method == "POST":
        c_code = int(request.form['company-code'])
        c_name = request.form['company']
        flight_type = request.form['flight-type']
        flight_model = request.form['flight-model']
        flight_no = request.form['flight-no']
        password = request.form['password']
        confirm_password = request.form['confirm-password']

        # Check if flight_no already exists
        existing_fleet = Fleet.query.filter_by(flight_no=flight_no).first()
        if existing_fleet:
            flash("Flight number already registered!", "warning")
            return redirect(url_for('register'))

        # Check password match
        if password != confirm_password:
            flash("Passwords do not match!", "warning")
            return redirect(url_for('register'))

        # Create new Fleet user
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        new_fleet = Fleet(
            c_code=c_code,
            c_name=c_name,
            c_email="hello@gmail.com",
            flight_type=flight_type,
            flight_model=flight_model,
            flight_no=flight_no,
            password=hashed_password
        )
        
        db.session.add(new_fleet)
        db.session.commit()

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=['GET', 'POST'])
def login():
    if request.method == "POST":
        login_id = request.form['flight-no'].strip()
        password = request.form['password'].strip()
    
        # 1. Try Fleet login by flight_no (string)
        fleet_user = Fleet.query.filter_by(flight_no=login_id).first()
        if fleet_user and bcrypt.check_password_hash(fleet_user.password, password):
            login_user(fleet_user)  # Flask-Login will use fleet_user.c_code as ID
            flash("Login successful!", "success")
            print("success")
            return redirect(url_for("map"))

        # 2. Try Admin login by EID (integer)
        if login_id.isdigit():
            admin = Admin.query.filter_by(EID=int(login_id)).first()
            if admin and bcrypt.check_password_hash(admin.Password, password):
                login_user(admin)
                flash("Welcome, Admin!", "success")
                return redirect(url_for("admin"))

        # 3. If neither match
        flash("Invalid ID or password.", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/forgot_password")
def forgot_password():
    return render_template("forgot_password.html")

@app.route("/about_us")
def about_us():
    api_key = os.getenv("GOOGLE_API_KEY")
    return render_template("aboutus.html", api_key=api_key)

@app.route("/admin", methods=["POST", "GET"])
@login_required
@role_required(Admin)
def admin():
    all_admin = Admin.query.all()
    all_fleet = Fleet.query.all()
    user = current_user.Name
    return render_template("admin.html", user=user, all_admin=all_admin, all_fleet=all_fleet)

@app.route('/logout')
@login_required
def logout():
    session.pop('airports', None)
    session.clear()
    logout_user()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for('login'))

from flask import jsonify

@app.route("/add_admin", methods=["POST"])
@role_required(Admin)
def add_admin():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "No data received"}), 400

    # Check if EID already exists
    existing_admin = Admin.query.filter_by(EID=data["EID"]).first()
    if existing_admin:
        return jsonify({"success": False, "message": "Admin ID already exists"}), 400

    # Hash the password before saving
    hashed_password = bcrypt.generate_password_hash(data["admin_password"]).decode("utf-8")

    new_admin = Admin(
        EID=data["EID"],
        Name=data["name"],
        Email=data["email_admin"],
        Password=hashed_password
    )

    db.session.add(new_admin)
    db.session.commit()

    return jsonify({"success": True, "message": "Admin added successfully"})


@app.route("/modify_admin", methods=["POST"])
@role_required(Admin)
def modify_admin():
    data = request.get_json()
    admin = Admin.query.filter_by(EID=data["EID"]).first()

    if not admin:
        return jsonify({"success": False, "message": "Admin not found"}), 404

    admin.Name = data["name"]
    admin.Email = data["email_admin"]
    db.session.commit()

    return jsonify({"success": True, "message": "Admin modified successfully"})


@app.route("/add_fleet", methods=["POST"])
@role_required(Admin)
def add_fleet():
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "No data received"}), 400

    # Check for duplicate flight number
    existing_fleet = Fleet.query.filter_by(flight_no=data["f_no"]).first()
    if existing_fleet:
        return jsonify({"success": False, "message": "Flight number already exists"}), 400

    hashed_password = bcrypt.generate_password_hash(data["f_password"]).decode("utf-8")

    new_fleet = Fleet(
        c_code=data["c_code"],
        c_name=data["c_name"],
        c_email=data["fleet_email"],
        flight_type=data["f_type"],
        flight_model=data["f_model"],
        flight_no=data["f_no"],
        password=hashed_password
    )

    db.session.add(new_fleet)
    db.session.commit()

    return jsonify({"success": True, "message": "Aircraft added successfully"})


@app.route("/modify_fleet", methods=["POST"])
@role_required(Admin)
def modify_fleet():
    data = request.get_json()
    fleet = Fleet.query.filter_by(c_code=data["c_code"]).first()

    if not fleet:
        return jsonify({"success": False, "message": "Fleet not found"}), 404

    fleet.c_name = data["c_name"]
    fleet.c_email = data["fleet_email"]
    fleet.flight_type = data["f_type"]
    fleet.flight_model = data["f_model"]
    fleet.flight_no = data["f_no"]
    db.session.commit()

    return jsonify({"success": True, "message": "Fleet modified successfully"})

@app.route("/delete_admin", methods=["POST"])
@role_required(Admin)
def delete_admin():
    data = request.get_json()
    admin_id = data.get("EID")

    if not admin_id:
        return jsonify({"success": False, "message": "No Admin ID provided"}), 400

    admin = Admin.query.filter_by(EID=admin_id).first()
    if not admin:
        return jsonify({"success": False, "message": "Admin not found"}), 404

    db.session.delete(admin)
    db.session.commit()

    return jsonify({"success": True, "message": f"Admin {admin_id} deleted successfully"})


@app.route("/delete_fleet", methods=["POST"])
@role_required(Admin)
def delete_fleet():
    data = request.get_json()
    fleet_code = data.get("c_code")

    if not fleet_code:
        return jsonify({"success": False, "message": "No Fleet Code provided"}), 400

    fleet = Fleet.query.filter_by(c_code=fleet_code).first()
    if not fleet:
        return jsonify({"success": False, "message": "Fleet not found"}), 404

    db.session.delete(fleet)
    db.session.commit()

    return jsonify({"success": True, "message": f"Fleet {fleet_code} deleted successfully"})


from flask import session, jsonify, request

@app.route('/emergency', methods=['POST'])
def emergency():
    data = request.get_json()
    latitude_value = data.get('latitude')
    longitude_value = data.get('longitude')
    timestamp = data.get('timestamp')
    print("Emergency triggered at:", timestamp)

    result = get_emergency_landing_recommendations(
        aircraft_type="A320",
        fuel_left=2000,
        latitude=latitude_value,
        longitude=longitude_value,
        fuel_unit="kg",
        altitude_ft=0.0,
        topk=5,
        verbose=True
    )

    airports = []
    for i in result["airports"]:
        airports.append({
            "rank" : i["rank"],
            "name": i["name"],
            "coords": [i["latitude"], i["longitude"]],
            "code": i["ident"]
        })
    print("Emergency airports:", airports)
    session["airports"] = airports  # for /map reload if needed
    print("Emergency airports stored in session")

    return jsonify({
        "status": "success",
        "message": "Emergency logged successfully",
        "airports": airports
    }), 200


if __name__ == "__main__":
    app.run(debug=True)