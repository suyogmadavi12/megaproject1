# app.py (Final Code with Smart Dashboard Flow)

from flask import Flask, render_template, request, redirect, url_for, flash
from sqlalchemy import func, distinct
from models import db, Beneficiary
import pandas as pd
import json
from datetime import datetime, date, timedelta

app = Flask(__name__)
# Flash messages ke liye ek secret key zaroori hai
app.secret_key = 'this-is-a-super-secret-key' 
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///beneficiaries.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# NAYA FLOW: Main page (/) ab upload page hai
@app.route('/')
def upload_page():
    return render_template('upload.html')

# NAYA FLOW: Dashboard ab /dashboard par hai aur smart hai
@app.route('/dashboard')
def dashboard():
    # Pehle check karo ki database mein koi data hai ya nahi
    if Beneficiary.query.count() == 0:
        # Agar database khaali hai, to user ko message ke saath upload page par bhejo
        flash('Database is empty. Please upload an Excel file to see the dashboard.', 'warning')
        return redirect(url_for('upload_page'))

    # Agar data hai, to hi dashboard ka baaki kaam karo
    summary_data = db.session.query(
        Beneficiary.block, 
        func.count(Beneficiary.id).label('total_houses'),
        func.count(distinct(Beneficiary.rhe_name)).label('total_rhes')
    ).group_by(Beneficiary.block).order_by(Beneficiary.block).all()
    
    chart_labels = [row.block for row in summary_data]
    chart_data = [row.total_houses for row in summary_data]
    
    return render_template('dashboard.html', 
                           summary=summary_data,
                           chart_labels=json.dumps(chart_labels), 
                           chart_data=json.dumps(chart_data))

# Details page ka route waisa hi rahega
@app.route('/block/<string:block_name>')
def block_details(block_name):
    search_rhe_name = request.args.get('rhe_query')
    search_beneficiary_name = request.args.get('beneficiary_query')
    query = Beneficiary.query.filter_by(block=block_name)
    if search_rhe_name:
        query = query.filter(Beneficiary.rhe_name.ilike(f'%{search_rhe_name}%'))
    if search_beneficiary_name:
        query = query.filter(Beneficiary.beneficiary_name.ilike(f'%{search_beneficiary_name}%'))
    beneficiaries_list = query.order_by(Beneficiary.beneficiary_name).all()
    
    delayed_projects = []
    today = date.today()
    one_year_ago = today - timedelta(days=365)
    for beneficiary in beneficiaries_list:
        try:
            credit_date = datetime.strptime(beneficiary.credit_date.split(' ')[0], '%Y-%m-%d').date()
            if credit_date < one_year_ago:
                delayed_projects.append(beneficiary)
        except (ValueError, AttributeError):
            continue
    
    total_count = len(beneficiaries_list)
    delayed_count = len(delayed_projects)

    rhe_workload_data = db.session.query(
        Beneficiary.rhe_name,
        func.count(Beneficiary.id).label('project_count')
    ).filter(Beneficiary.block == block_name).group_by(Beneficiary.rhe_name).order_by(func.count(Beneficiary.id).desc()).all()
    rhe_chart_labels = [row.rhe_name for row in rhe_workload_data]
    rhe_chart_data = [row.project_count for row in rhe_workload_data]

    on_time_count = total_count - delayed_count
    status_chart_data = [on_time_count, delayed_count]
    
    return render_template('details.html', 
                           beneficiaries=beneficiaries_list, 
                           block_name=block_name,
                           rhe_query=search_rhe_name,
                           beneficiary_query=search_beneficiary_name,
                           total_count=total_count,
                           delayed_count=delayed_count,
                           delayed_projects=delayed_projects,
                           rhe_chart_labels=json.dumps(rhe_chart_labels),
                           rhe_chart_data=json.dumps(rhe_chart_data),
                           status_chart_data=json.dumps(status_chart_data))

# File upload ka logic waisa hi rahega
@app.route('/upload-file', methods=['POST'])
def upload_file_action():
    excel_file = request.files.get('excel_file')
    if not excel_file:
        flash('No file selected! Please choose an Excel file to upload.', 'danger')
        return redirect(url_for('upload_page'))
    try:
        # Purana data delete karo
        db.session.query(Beneficiary).delete()
        db.session.commit()
        
        df = pd.read_excel(excel_file)
        for index, row in df.iterrows():
            reg_no_raw = row.get('Reg_no')
            if pd.isna(reg_no_raw):
                continue
            reg_no = str(reg_no_raw).strip()
            
            # (Duplicate check ki ab zaroorat nahi kyunki hum pehle hi sab delete kar chuke hain)

            try: credit_date_obj = pd.to_datetime(row.get('Credit Date')).strftime('%Y-%m-%d')
            except: credit_date_obj = ''
            try: end_date_obj = pd.to_datetime(row.get('End Date')).strftime('%Y-%m-%d')
            except: end_date_obj = ''

            new_beneficiary = Beneficiary(
                block=str(row.get('BLOCK', 'Unknown')).strip(),
                rhe_name=str(row.get('RHE NAME', 'N/A')).strip(),
                panchayat=str(row.get('Panchayat', 'N/A')).strip(),
                village_name=str(row.get('Village Name', 'N/A')).strip(),
                reg_no=reg_no,
                beneficiary_name=str(row.get('Beneficiary', 'N/A')).strip(),
                amount_released=int(row.get('Amount Released', 0)),
                installment=int(row.get('Installment', 0)),
                credit_date=credit_date_obj,
                end_date=end_date_obj,
                month=str(row.get('Month', ''))
            )
            db.session.add(new_beneficiary)
        
        db.session.commit()
        flash('File uploaded and data processed successfully!', 'success')
        return redirect(url_for('dashboard'))
    except Exception as e:
        flash(f"An error occurred: {e}. Please check your Excel file.", 'danger')
        return redirect(url_for('upload_page'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)