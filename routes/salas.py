from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required
from models import db, Sala
from routes.utils import admin_required

salas_bp = Blueprint('salas', __name__, url_prefix='/salas')


@salas_bp.route('/')
@login_required
def lista():
    salas = Sala.query.order_by(Sala.nombre).all()
    return render_template('salas/lista.html', salas=salas)


@salas_bp.route('/nueva', methods=['GET', 'POST'])
@login_required
@admin_required
def nueva():
    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        capacidad = request.form.get('capacidad')
        descripcion = request.form.get('descripcion', '').strip()
        sala = Sala(nombre=nombre, capacidad=int(capacidad), descripcion=descripcion)
        db.session.add(sala)
        db.session.commit()
        flash(f'Sala "{nombre}" creada exitosamente.', 'success')
        return redirect(url_for('salas.lista'))
    return render_template('salas/form.html', sala=None, accion='Crear')


@salas_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar(id):
    sala = db.get_or_404(Sala, id)
    if request.method == 'POST':
        sala.nombre = request.form.get('nombre', '').strip()
        sala.capacidad = int(request.form.get('capacidad'))
        sala.descripcion = request.form.get('descripcion', '').strip()
        db.session.commit()
        flash('Sala actualizada correctamente.', 'success')
        return redirect(url_for('salas.lista'))
    return render_template('salas/form.html', sala=sala, accion='Editar')


@salas_bp.route('/<int:id>/eliminar', methods=['POST'])
@login_required
@admin_required
def eliminar(id):
    sala = db.get_or_404(Sala, id)
    db.session.delete(sala)
    db.session.commit()
    flash(f'Sala "{sala.nombre}" eliminada.', 'success')
    return redirect(url_for('salas.lista'))
