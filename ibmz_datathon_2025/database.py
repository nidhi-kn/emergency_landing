from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from flask_login import UserMixin


db = SQLAlchemy()

class Fleet(db.Model, UserMixin):
    __tablename__ = "fleet"

    c_code = db.Column(db.Integer, primary_key=True)
    c_name = db.Column(db.String(200), nullable=False)
    c_email = db.Column(db.String(200), nullable=False)
    flight_type = db.Column(db.String(200), nullable=False)
    flight_model = db.Column(db.String(200), nullable=False)
    flight_no = db.Column(db.String(200), nullable=False, unique=True)
    password = db.Column(db.String(200), nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.now)

    def get_id(self):
        # Prefix 'F-' to differentiate Fleet users
        return f"F-{self.c_code}"

    def get_role(self):
        return "Fleet"

class Admin(db.Model, UserMixin):
    __tablename__ = "admin"

    EID = db.Column(db.Integer, primary_key=True)
    Name = db.Column(db.String(200), nullable=False)
    Email = db.Column(db.String(200), nullable=False, unique=True)
    Password = db.Column(db.String(200), nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.now)

    def get_id(self):
        # Prefix 'A-' to differentiate Admins
        return f"A-{self.EID}"

    def get_role(self):
        return "Admin"