import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Auto-initialize database on startup (crucial for ephemeral platforms like Render)
from init_db import init_db
with app.app_context():
    init_db()

def get_db_connection():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DB_NAME'])
        g.db.row_factory = sqlite3.Row
        g.cursor = g.db.cursor()
    return g.db, g.cursor

@app.teardown_appcontext
def close_db(error):
    cursor = g.pop('cursor', None)
    if cursor is not None:
        cursor.close()
        
    db = g.pop('db', None)
    if db is not None:
        db.close()

# Helper to require login
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in first.", "danger")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- Routes Placeholder ---

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        db, cursor = get_db_connection()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    db, cursor = get_db_connection()
    
    # Auto-Discard expired units globally
    cursor.execute("UPDATE blood_units SET status='Discarded' WHERE expiry_date < date('now') AND status='Available'")
    db.commit()
    
    stats = {
        'total_donors': 0,
        'total_available': 0,
        'pending_requests': 0,
        'expiring_soon': 0,
        'blood_groups': {bg: 0 for bg in ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']}
    }
    
    cursor.execute("SELECT COUNT(*) as count FROM donors")
    stats['total_donors'] = cursor.fetchone()['count']
    
    cursor.execute("SELECT SUM(quantity_ml) as total FROM blood_units WHERE status='Available'")
    res = cursor.fetchone()
    stats['total_available'] = res['total'] if res['total'] else 0
    
    cursor.execute("SELECT COUNT(*) as count FROM requests WHERE status='Pending'")
    stats['pending_requests'] = cursor.fetchone()['count']
    
    cursor.execute("SELECT COUNT(*) as count FROM blood_units WHERE status='Available' AND expiry_date BETWEEN date('now') AND date('now', '+7 days')")
    stats['expiring_soon'] = cursor.fetchone()['count']
    
    cursor.execute("SELECT blood_group, COUNT(*) as count FROM blood_units WHERE status='Available' GROUP BY blood_group")
    for row in cursor.fetchall():
        stats['blood_groups'][row['blood_group']] = row['count']
        
    cursor.execute("SELECT name, blood_group, last_donation_date FROM donors ORDER BY id DESC LIMIT 5")
    recent_donors = cursor.fetchall()
    
    cursor.execute("SELECT patient_name, blood_group_required, units_required, status FROM requests ORDER BY id DESC LIMIT 5")
    recent_requests = cursor.fetchall()
    
    return render_template('dashboard.html', stats=stats, recent_donors=recent_donors, recent_requests=recent_requests)

# --- Donor Management ---

@app.route('/donors')
@login_required
def donors():
    db, cursor = get_db_connection()
    cursor.execute("SELECT * FROM donors ORDER BY id DESC")
    donors_list = cursor.fetchall()
    return render_template('donors.html', donors=donors_list)

@app.route('/donors/add', methods=['GET', 'POST'])
@login_required
def add_donor():
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        blood_group = request.form['blood_group']
        phone = request.form['phone']
        address = request.form['address']
        last_donation_date = request.form['last_donation_date'] or None
        
        db, cursor = get_db_connection()
        cursor.execute('''
            INSERT INTO donors (name, age, gender, blood_group, phone, address, last_donation_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (name, age, gender, blood_group, phone, address, last_donation_date))
        db.commit()
        flash('Donor added successfully!', 'success')
        return redirect(url_for('donors'))
        
    return render_template('donor_form.html', donor=None)

@app.route('/donors/edit/<int:donor_id>', methods=['GET', 'POST'])
@login_required
def edit_donor(donor_id):
    db, cursor = get_db_connection()
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        blood_group = request.form['blood_group']
        phone = request.form['phone']
        address = request.form['address']
        last_donation_date = request.form['last_donation_date'] or None
        
        cursor.execute('''
            UPDATE donors SET name=?, age=?, gender=?, blood_group=?, phone=?, address=?, last_donation_date=?
            WHERE id=?
        ''', (name, age, gender, blood_group, phone, address, last_donation_date, donor_id))
        db.commit()
        flash('Donor updated successfully!', 'success')
        return redirect(url_for('donors'))
        
    cursor.execute("SELECT * FROM donors WHERE id=?", (donor_id,))
    donor = cursor.fetchone()
    return render_template('donor_form.html', donor=donor)

@app.route('/donors/delete/<int:donor_id>')
@login_required
def delete_donor(donor_id):
    db, cursor = get_db_connection()
    cursor.execute("DELETE FROM donors WHERE id=?", (donor_id,))
    db.commit()
    flash('Donor deleted successfully!', 'success')
    return redirect(url_for('donors'))

# --- Blood Units Management ---

@app.route('/blood-units')
@login_required
def blood_units():
    db, cursor = get_db_connection()
    
    # Auto-Discard expired units
    cursor.execute("UPDATE blood_units SET status='Discarded' WHERE expiry_date < date('now') AND status='Available'")
    db.commit()
    
    bg_filter = request.args.get('bg_filter')
    status_filter = request.args.get('status_filter')
    
    query = """
        SELECT b.*, d.name as donor_name 
        FROM blood_units b 
        JOIN donors d ON b.donor_id = d.id 
        WHERE 1=1
    """
    params = []
    
    if bg_filter:
        query += " AND b.blood_group = ?"
        params.append(bg_filter)
    if status_filter:
        query += " AND b.status = ?"
        params.append(status_filter)
        
    query += " ORDER BY b.collection_date DESC, b.id DESC"
    
    cursor.execute(query, tuple(params))
    units_list = cursor.fetchall()
    
    return render_template('blood_units.html', blood_units=units_list)

@app.route('/blood-units/add', methods=['GET', 'POST'])
@login_required
def add_blood_unit():
    db, cursor = get_db_connection()
    
    from datetime import datetime, date, timedelta
    
    if request.method == 'POST':
        donor_id = request.form['donor_id']
        collection_date_str = request.form['collection_date']
        quantity_ml = request.form['quantity_ml']
        
        # Determine blood_group from donor
        cursor.execute("SELECT blood_group FROM donors WHERE id = ?", (donor_id,))
        donor = cursor.fetchone()
        if not donor:
            flash("Invalid donor selected.", "danger")
            return redirect(url_for('add_blood_unit'))
            
        blood_group = donor['blood_group']
        
        # Calculate expiry date
        collection_date = datetime.strptime(collection_date_str, '%Y-%m-%d').date()
        expiry_date = collection_date + timedelta(days=42)
        
        # Auto-update status based on expiry
        status = 'Discarded' if expiry_date < date.today() else 'Available'
        
        cursor.execute('''
            INSERT INTO blood_units (donor_id, blood_group, collection_date, expiry_date, quantity_ml, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (donor_id, blood_group, collection_date, expiry_date, quantity_ml, status))
        
        # Update donor's last_donation_date
        cursor.execute("UPDATE donors SET last_donation_date = ? WHERE id = ?", (collection_date, donor_id))
        
        db.commit()
        flash('Blood unit collected successfully!', 'success')
        return redirect(url_for('blood_units'))
        
    cursor.execute("SELECT id, name, blood_group, phone FROM donors ORDER BY name")
    donors = cursor.fetchall()
    return render_template('blood_unit_form.html', donors=donors, today=date.today().strftime('%Y-%m-%d'))

@app.route('/blood-units/delete/<int:unit_id>')
@login_required
def delete_blood_unit(unit_id):
    db, cursor = get_db_connection()
    cursor.execute("DELETE FROM blood_units WHERE id=?", (unit_id,))
    db.commit()
    flash('Blood unit deleted.', 'success')
    return redirect(url_for('blood_units'))

# --- Patient Requests Management ---

@app.route('/requests')
@login_required
def requests_list():
    db, cursor = get_db_connection()
    cursor.execute("SELECT * FROM requests ORDER BY request_date DESC, id DESC")
    req_list = cursor.fetchall()
    return render_template('requests.html', requests=req_list)

@app.route('/requests/add', methods=['GET', 'POST'])
@login_required
def add_request():
    from datetime import date
    if request.method == 'POST':
        patient_name = request.form['patient_name']
        hospital_name = request.form['hospital_name']
        blood_group = request.form['blood_group_required']
        units = request.form['units_required']
        req_date = request.form['request_date']
        
        db, cursor = get_db_connection()
        cursor.execute('''
            INSERT INTO requests (patient_name, hospital_name, blood_group_required, units_required, request_date, status)
            VALUES (?, ?, ?, ?, ?, 'Pending')
        ''', (patient_name, hospital_name, blood_group, units, req_date))
        db.commit()
        flash('Blood request submitted successfully!', 'success')
        return redirect(url_for('requests_list'))
        
    return render_template('request_form.html', today=date.today().strftime('%Y-%m-%d'))

@app.route('/requests/update/<int:request_id>', methods=['POST'])
@login_required
def update_request(request_id):
    action = request.form.get('action')
    db, cursor = get_db_connection()
    
    if action == 'Approve':
        # Check stock availability first
        cursor.execute("SELECT blood_group_required, units_required FROM requests WHERE id=?", (request_id,))
        req = cursor.fetchone()
        
        if req:
            bg = req['blood_group_required']
            units_req = req['units_required']
            cursor.execute("SELECT SUM(quantity_ml) as total, COUNT(*) as units_count FROM blood_units WHERE status='Available' AND blood_group=?", (bg,))
            res = cursor.fetchone()
            available_units = res['units_count'] if res['units_count'] else 0
            
            if available_units >= units_req:
                cursor.execute("UPDATE requests SET status='Approved' WHERE id=?", (request_id,))
                db.commit()
                flash('Request approved! You can now issue the blood units.', 'success')
            else:
                flash(f'Cannot approve! Not enough available units for {bg}. Needed: {units_req}, Available: {available_units}.', 'danger')
        else:
            flash('Request not found.', 'danger')
            
    elif action == 'Reject':
        cursor.execute("UPDATE requests SET status='Rejected' WHERE id=?", (request_id,))
        db.commit()
        flash('Request rejected.', 'info')
        
    return redirect(url_for('requests_list'))

# --- Blood Issue Management ---

@app.route('/issues')
@login_required
def issues_list():
    db, cursor = get_db_connection()
    query = """
        SELECT i.id, i.request_id, i.blood_unit_id, i.issue_date, 
               r.patient_name, b.blood_group
        FROM issued_blood i
        JOIN requests r ON i.request_id = r.id
        JOIN blood_units b ON i.blood_unit_id = b.id
        ORDER BY i.issue_date DESC, i.id DESC
    """
    cursor.execute(query)
    issues = cursor.fetchall()
    return render_template('issues.html', issues=issues)

@app.route('/issue-blood/<int:request_id>', methods=['GET', 'POST'])
@login_required
def issue_blood(request_id):
    db, cursor = get_db_connection()
    from datetime import date
    
    cursor.execute("SELECT * FROM requests WHERE id=?", (request_id,))
    req = cursor.fetchone()
    if not req or req['status'] != 'Approved':
        flash("Invalid or non-approved request.", "danger")
        return redirect(url_for('requests_list'))
        
    cursor.execute("SELECT COUNT(*) as count FROM issued_blood WHERE request_id=?", (request_id,))
    issued_count = cursor.fetchone()['count']
    
    if request.method == 'POST':
        unit_ids = request.form.getlist('unit_ids')
        issue_date = request.form['issue_date']
        needed = req['units_required'] - issued_count
        
        if not unit_ids:
            flash("No units selected.", "warning")
            return redirect(url_for('issue_blood', request_id=request_id))
            
        if len(unit_ids) > needed:
            flash(f"You selected {len(unit_ids)} units, but only {needed} more are needed.", "danger")
            return redirect(url_for('issue_blood', request_id=request_id))
            
        for uid in unit_ids:
            # Re-verify availability to prevent race conditions
            cursor.execute("SELECT status FROM blood_units WHERE id=?", (uid,))
            status_res = cursor.fetchone()
            if status_res and status_res['status'] == 'Available':
                cursor.execute("INSERT INTO issued_blood (request_id, blood_unit_id, issue_date) VALUES (?, ?, ?)", (request_id, uid, issue_date))
                cursor.execute("UPDATE blood_units SET status='Used' WHERE id=?", (uid,))
            else:
                flash(f"Unit #{uid} is no longer available.", "danger")
                db.commit()
                return redirect(url_for('issue_blood', request_id=request_id))
                
        db.commit()
        flash(f"Successfully issued {len(unit_ids)} blood unit(s).", "success")
        return redirect(url_for('requests_list'))
        
    cursor.execute("""
        SELECT id, expiry_date, quantity_ml 
        FROM blood_units 
        WHERE blood_group=? AND status='Available' 
        ORDER BY expiry_date ASC
    """, (req['blood_group_required'],))
    available_units = cursor.fetchall()
    
    return render_template('issue_blood.html', req=req, issued_count=issued_count, 
                           available_units=available_units, today=date.today().strftime('%Y-%m-%d'))

# --- Reports Management ---

@app.route('/reports')
@login_required
def reports():
    db, cursor = get_db_connection()
    
    # 1. Daily collection
    cursor.execute("""
        SELECT collection_date, COUNT(*) as total, SUM(quantity_ml) as volume 
        FROM blood_units 
        GROUP BY collection_date 
        ORDER BY collection_date DESC LIMIT 30
    """)
    daily = cursor.fetchall()
    
    # 2. Monthly donation
    cursor.execute("""
        SELECT strftime('%Y-%m', collection_date) as month, COUNT(*) as total 
        FROM blood_units 
        GROUP BY month 
        ORDER BY month DESC LIMIT 12
    """)
    monthly = cursor.fetchall()
    
    # 3. Blood Stock Summary
    cursor.execute("""
        SELECT blood_group, COUNT(*) as units, SUM(quantity_ml) as volume 
        FROM blood_units 
        WHERE status='Available' 
        GROUP BY blood_group
    """)
    stock = cursor.fetchall()
    
    # 4. Discarded Units
    cursor.execute("""
        SELECT b.id, b.blood_group, b.expiry_date, d.name as donor_name 
        FROM blood_units b 
        JOIN donors d ON b.donor_id = d.id 
        WHERE b.status='Discarded' 
        ORDER BY b.expiry_date DESC LIMIT 30
    """)
    discarded = cursor.fetchall()
    
    return render_template('reports.html', daily=daily, monthly=monthly, stock=stock, discarded=discarded)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))