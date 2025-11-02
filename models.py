# models.py
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Beneficiary(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    block = db.Column(db.String(100))
    rhe_name = db.Column(db.String(150))
    panchayat = db.Column(db.String(100))
    village_name = db.Column(db.String(100))
    reg_no = db.Column(db.String(100), unique=True)
    beneficiary_name = db.Column(db.String(200))
    amount_released = db.Column(db.Integer)
    installment = db.Column(db.Integer)
    credit_date = db.Column(db.String(50))
    end_date = db.Column(db.String(50))
    month = db.Column(db.String(50))