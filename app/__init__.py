from flask import Flask
from app.models import db
import os

def create_app(config_name='default'):
    app = Flask(__name__,
                template_folder='templates',
                static_folder='../static')

    from app.config import Config
    app.config.from_object(Config)

    db.init_app(app)

    from app.routes import bp as main_bp
    app.register_blueprint(main_bp)

    from app.routes.auth import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

    from app.routes.department import bp as dept_bp
    app.register_blueprint(dept_bp, url_prefix='/api/departments')

    from app.routes.employee import bp as emp_bp
    app.register_blueprint(emp_bp, url_prefix='/api/employees')

    from app.routes.invoice import bp as invoice_bp
    app.register_blueprint(invoice_bp, url_prefix='/api/invoices')

    from app.routes.reimbursement import bp as reimburse_bp
    app.register_blueprint(reimburse_bp, url_prefix='/api/reimbursements')

    with app.app_context():
        db.create_all()

    return app
