from datetime import datetime, timezone
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
from models import db, Sala, Reserva

reservas_bp = Blueprint('reservas', __name__)


@reservas_bp.route('/dashboard')
@login_required
def dashboard():
    ahora = datetime.now(timezone.utc)
    base = Reserva.query.filter(Reserva.estado == 'activa', Reserva.fecha_fin >= ahora)
    if current_user.rol != 'admin':
        base = base.filter(Reserva.id_usuario == current_user.id)
    reservas = base.order_by(Reserva.fecha_inicio).all()
    return render_template('dashboard.html', reservas=reservas)


@reservas_bp.route('/reservas')
@login_required
def lista():
    base = Reserva.query
    if current_user.rol != 'admin':
        base = base.filter(Reserva.id_usuario == current_user.id)
    reservas = base.order_by(Reserva.fecha_inicio.desc()).all()
    return render_template('reservas/lista.html', reservas=reservas)


@reservas_bp.route('/reservas/nueva', methods=['GET', 'POST'])
@login_required
def nueva():
    salas = Sala.query.order_by(Sala.nombre).all()
    if request.method == 'POST':
        id_sala_raw = request.form.get('id_sala')
        fecha_inicio_str = request.form.get('fecha_inicio')
        fecha_fin_str = request.form.get('fecha_fin')

        try:
            id_sala = int(id_sala_raw)
        except (ValueError, TypeError):
            flash('Sala inválida.', 'danger')
            return render_template('reservas/form.html', salas=salas)

        if not db.session.get(Sala, id_sala):
            flash('La sala seleccionada no existe.', 'danger')
            return render_template('reservas/form.html', salas=salas)

        try:
            fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%dT%H:%M')
            fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%dT%H:%M')
        except (ValueError, TypeError):
            flash('Formato de fecha inválido.', 'danger')
            return render_template('reservas/form.html', salas=salas)

        if fecha_inicio >= fecha_fin:
            flash('La hora de inicio debe ser anterior a la hora de fin.', 'danger')
            return render_template('reservas/form.html', salas=salas)

        if Reserva.hay_traslape(id_sala, fecha_inicio, fecha_fin):
            sala = db.session.get(Sala, id_sala)
            flash(
                f'La sala "{sala.nombre}" ya tiene una reserva en ese horario. '
                'Elige otro horario o sala.',
                'danger'
            )
            return render_template('reservas/form.html', salas=salas)

        reserva = Reserva(
            id_usuario=current_user.id,
            id_sala=id_sala,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
        )
        db.session.add(reserva)
        db.session.commit()
        flash('Reserva creada exitosamente.', 'success')
        return redirect(url_for('reservas.dashboard'))

    return render_template('reservas/form.html', salas=salas)


@reservas_bp.route('/reservas/<int:id>/cancelar', methods=['POST'])
@login_required
def cancelar(id):
    reserva = db.get_or_404(Reserva, id)
    if reserva.id_usuario != current_user.id and current_user.rol != 'admin':
        flash('No tienes permiso para cancelar esta reserva.', 'danger')
        return redirect(url_for('reservas.lista'))
    reserva.estado = 'cancelada'
    db.session.commit()
    flash('Reserva cancelada.', 'success')
    return redirect(url_for('reservas.lista'))
