from flask import Blueprint, render_template, session, redirect, url_for
from functools import wraps

bp = Blueprint('main', __name__)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/')
@login_required
def index():
    return render_template('dashboard.html')

@bp.route('/departments')
@login_required
def departments():
    return render_template('departments.html')

@bp.route('/employees')
@login_required
def employees():
    return render_template('employees.html')

@bp.route('/invoices')
@login_required
def invoices():
    return render_template('invoices.html')

@bp.route('/reimbursements')
@login_required
def reimbursements():
    return render_template('reimbursements.html')
