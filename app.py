import os
import time
from flask import Flask
from flask_login import LoginManager
from models import db, Usuario, Sala


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'cambiar-en-produccion')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
        'DATABASE_URL',
        'postgresql://postgres:postgres@db:5432/reservas'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Debes iniciar sesión para acceder.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(Usuario, int(user_id))

    from routes.auth import auth_bp
    from routes.salas import salas_bp
    from routes.reservas import reservas_bp
    from routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(salas_bp)
    app.register_blueprint(reservas_bp)
    app.register_blueprint(admin_bp)

    return app


def init_db(app):
    with app.app_context():
        retries = 10
        while retries > 0:
            try:
                db.create_all()
                _seed(app)
                break
            except Exception as exc:
                retries -= 1
                if retries == 0:
                    raise exc
                print(f"BD no disponible, reintentando... ({retries} intentos restantes)")
                time.sleep(3)


def _seed(app):
    if Usuario.query.filter_by(email='admin@reservas.com').first():
        return

    admin = Usuario(nombre='Administrador', email='admin@reservas.com', rol='admin')
    admin.set_password('admin123')

    user = Usuario(nombre='Juan Pérez', email='usuario@reservas.com', rol='usuario')
    user.set_password('usuario123')

    salas = [
        Sala(nombre='Sala A', capacidad=10, descripcion='Sala de reuniones pequeña'),
        Sala(nombre='Sala B', capacidad=20, descripcion='Sala de conferencias'),
        Sala(nombre='Sala C', capacidad=5,  descripcion='Sala de entrevistas'),
    ]

    db.session.add_all([admin, user] + salas)
    db.session.commit()
    print("Datos iniciales creados.")


if __name__ == '__main__':
    app = create_app()
    init_db(app)
    app.run(host='0.0.0.0', port=5000)
