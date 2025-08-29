from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Asignacion, Empleado, Empresa
from app.forms import AsignacionForm

# Crear el Blueprint
bp = Blueprint('asignaciones', __name__)

@bp.route('/')
@login_required
def list_asignaciones():
    # Obtener todas las asignaciones, ordenadas por fecha descendente
    asignaciones = Asignacion.query.order_by(Asignacion.fecha.desc()).all()
    return render_template('asignaciones/list.html', title='Asignaciones', asignaciones=asignaciones)

@bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_asignacion():
    if not current_user.es_administrador:
        flash('No tienes permisos para acceder a esta página', 'danger')
        return redirect(url_for('main.index'))
    
    form = AsignacionForm()
    if form.validate_on_submit():
        asignacion = Asignacion(
            fecha=form.fecha.data,
            empleado_id=form.empleado_id.data,
            empresa_id=form.empresa_id.data,
            supervisor_id=form.supervisor_id.data,
            detalles=form.detalles.data
        )
        db.session.add(asignacion)
        db.session.commit()
        flash('Asignación creada exitosamente', 'success')
        return redirect(url_for('asignaciones.list_asignaciones'))
    
    return render_template('asignaciones/create.html', title='Crear Asignación', form=form)

@bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_asignacion(id):
    if not current_user.es_administrador:
        flash('No tienes permisos para acceder a esta página', 'danger')
        return redirect(url_for('main.index'))
    
    asignacion = Asignacion.query.get_or_404(id)
    form = AsignacionForm(obj=asignacion)
    
    if form.validate_on_submit():
        asignacion.fecha = form.fecha.data
        asignacion.empleado_id = form.empleado_id.data
        asignacion.empresa_id = form.empresa_id.data
        asignacion.supervisor_id = form.supervisor_id.data
        asignacion.detalles = form.detalles.data
        
        db.session.commit()
        flash('Asignación actualizada exitosamente', 'success')
        return redirect(url_for('asignaciones.list_asignaciones'))
    
    return render_template('asignaciones/edit.html', title='Editar Asignación', form=form, asignacion=asignacion)

@bp.route('/delete/<int:id>')
@login_required
def delete_asignacion(id):
    if not current_user.es_administrador:
        flash('No tienes permisos para acceder a esta página', 'danger')
        return redirect(url_for('main.index'))
    
    asignacion = Asignacion.query.get_or_404(id)
    db.session.delete(asignacion)
    db.session.commit()
    flash('Asignación eliminada exitosamente', 'success')
    return redirect(url_for('asignaciones.list_asignaciones'))