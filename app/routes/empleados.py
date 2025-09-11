


from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import Empleado, Asignacion
from app.forms import EmpleadoEditForm
from app.utils.curp_utils import consultar_curp

bp = Blueprint('empleados', __name__)

@bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_empleado(id):
    if not current_user.es_administrador:
        flash('No tienes permisos para realizar esta acción', 'danger')
        return redirect(url_for('empleados.list_empleados'))
    empleado = Empleado.query.get_or_404(id)
    db.session.delete(empleado)
    db.session.commit()
    flash('Empleado eliminado exitosamente', 'success')
    return redirect(url_for('empleados.list_empleados'))

@bp.route('/')
@login_required
def list_empleados():
    empleados = Empleado.query.all()
    return render_template('empleados/list.html', title='Empleados', empleados=empleados)

@bp.route('/<int:id>')
@login_required
def detail_empleado(id):
    empleado = Empleado.query.get_or_404(id)
    return render_template('empleados/detail.html', title='Detalle Empleado', empleado=empleado, Asignacion=Asignacion)

@bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_empleado():
    if not current_user.es_administrador:
        flash('No tienes permisos para acceder a esta página', 'danger')
        return redirect(url_for('main.index'))
    
    form = EmpleadoEditForm()
    if form.validate_on_submit():
        # Generar username automáticamente: primer nombre + iniciales de apellidos
        nombre = form.nombre.data.strip().split()[0].upper() if form.nombre.data else ''
        ap_pat = form.apellido_paterno.data.strip()[0].upper() if form.apellido_paterno.data else ''
        ap_mat = form.apellido_materno.data.strip()[0].upper() if form.apellido_materno.data else ''
        username_auto = f"{nombre}{ap_pat}{ap_mat}"
        # Generar password automáticamente: primeros 8 de la curp
        curp_val = form.curp.data.strip().upper() if form.curp.data else ''
        password_auto = curp_val[:8]

        empleado = Empleado(
            telefono=form.telefono.data,
            nombre=form.nombre.data,
            apellido_paterno=form.apellido_paterno.data,
            apellido_materno=form.apellido_materno.data,
            nss=form.nss.data,
            curp=curp_val,
            fecha_nacimiento=form.fecha_nacimiento.data,
            fecha_ingreso=form.fecha_ingreso.data,
            puesto=form.puesto.data,
            es_supervisor=form.es_supervisor.data,
            username=username_auto,
            sexo=form.sexo.data
        )
        empleado.set_password(password_auto)
        db.session.add(empleado)
        db.session.commit()
        flash(f'Empleado creado exitosamente. Usuario: {username_auto} | Contraseña: {password_auto}', 'success')
        return redirect(url_for('empleados.list_empleados'))
    return render_template('empleados/create.html', title='Crear Empleado', form=form)

@bp.route('/delete_periodo/<int:empleado_id>/<int:periodo_id>')
@login_required
def delete_periodo(empleado_id, periodo_id):
    if not current_user.es_administrador:
        flash('No tienes permisos para realizar esta acción', 'danger')
        return redirect(url_for('empleados.edit_empleado', id=empleado_id))
    from app.models import EmpleadoEstatusPeriodo
    periodo = EmpleadoEstatusPeriodo.query.get_or_404(periodo_id)
    db.session.delete(periodo)
    db.session.commit()
    flash('Periodo eliminado correctamente', 'success')
    return redirect(url_for('empleados.edit_empleado', id=empleado_id))

    
@bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_empleado(id):
    if not current_user.es_administrador:
        flash('No tienes permisos para acceder a esta página', 'danger')
        return redirect(url_for('main.index'))
    
    empleado = Empleado.query.get_or_404(id)
    
    # Pasar la instancia del empleado al formulario para las validaciones
    form = EmpleadoEditForm(obj=empleado)
    
    if form.validate_on_submit():
        # Verificar si los campos únicos cambiaron
        if form.telefono.data != empleado.telefono:
            empleado_existente = Empleado.query.filter_by(telefono=form.telefono.data).first()
            if empleado_existente and empleado_existente.id != empleado.id:
                flash('Ya existe un empleado con este teléfono', 'danger')
                return render_template('empleados/edit.html', title='Editar Empleado', form=form, empleado=empleado)

        # Validar curp única
        if form.curp.data != empleado.curp:
            curp_existente = Empleado.query.filter_by(curp=form.curp.data).first()
            if curp_existente and curp_existente.id != empleado.id:
                flash('Ya existe un empleado con esta CURP', 'danger')
                return render_template('empleados/edit.html', title='Editar Empleado', form=form, empleado=empleado)


        # Actualizar los campos generales
        empleado.nombre = form.nombre.data
        empleado.apellido_paterno = form.apellido_paterno.data
        empleado.apellido_materno = form.apellido_materno.data
        empleado.nss = form.nss.data
        empleado.curp = form.curp.data
        empleado.fecha_nacimiento = form.fecha_nacimiento.data
        empleado.fecha_ingreso = form.fecha_ingreso.data
        empleado.puesto = form.puesto.data
        empleado.es_supervisor = form.es_supervisor.data
        empleado.username = form.username.data
        empleado.sexo = form.sexo.data


        # --- Lógica de historial de periodos de estatus ---
        from app.models import EmpleadoEstatusPeriodo
        estatus_nuevo = form.estatus.data
        fecha_inicio = form.estatus_fecha_inicio.data
        fecha_fin = form.estatus_fecha_fin.data
        estatus_actual = empleado.estatus
        empleado.estatus = estatus_nuevo

        # Si el estatus es especial, actualizar o crear periodo
        periodo_id = request.form.get('periodo_id')
        if estatus_nuevo in ['Inactivo', 'Vacaciones', 'Incapacidad'] and fecha_inicio:
            if periodo_id:
                periodo = EmpleadoEstatusPeriodo.query.filter_by(id=periodo_id, empleado_id=empleado.id).first()
                if periodo:
                    periodo.fecha_inicio = fecha_inicio
                    periodo.fecha_fin = fecha_fin
                else:
                    # Si no se encuentra, crear uno nuevo
                    periodo = EmpleadoEstatusPeriodo(
                        empleado_id=empleado.id,
                        estatus=estatus_nuevo,
                        fecha_inicio=fecha_inicio,
                        fecha_fin=fecha_fin
                    )
                    db.session.add(periodo)
            else:
                periodo = EmpleadoEstatusPeriodo(
                    empleado_id=empleado.id,
                    estatus=estatus_nuevo,
                    fecha_inicio=fecha_inicio,
                    fecha_fin=fecha_fin
                )
                db.session.add(periodo)

        # Lógica para cambiar a 'Activo' solo si ya terminó el último periodo especial
        if estatus_nuevo == 'Activo':
            from datetime import date
            periodos_especiales = empleado.estatus_periodos.filter(EmpleadoEstatusPeriodo.estatus.in_(['Inactivo', 'Vacaciones', 'Incapacidad'])).order_by(EmpleadoEstatusPeriodo.fecha_fin.desc()).all()
            periodo_abierto = empleado.estatus_periodos.filter(EmpleadoEstatusPeriodo.fecha_fin == None, EmpleadoEstatusPeriodo.estatus.in_(['Inactivo', 'Vacaciones', 'Incapacidad'])).first()
            puede_activar = True
            if periodo_abierto:
                puede_activar = False
            elif periodos_especiales:
                ultimo = periodos_especiales[0]
                if ultimo.fecha_fin and ultimo.fecha_fin >= date.today():
                    puede_activar = False
            if puede_activar:
                empleado.estatus = 'Activo'
            else:
                # Mantener el estatus anterior si aún no termina el periodo especial
                pass
        else:
            # Si se proporciona fecha_fin en el periodo especial, cerrar periodos abiertos
            if fecha_fin:
                periodos_abiertos = empleado.estatus_periodos.filter(EmpleadoEstatusPeriodo.fecha_fin == None, EmpleadoEstatusPeriodo.estatus==estatus_nuevo).all()
                for periodo in periodos_abiertos:
                    periodo.fecha_fin = fecha_fin

        # (Opcional) Limpiar los campos de fechas antiguos
        empleado.estatus_fecha_inicio = None
        empleado.estatus_fecha_fin = None

        if form.supervisor_id.data != 0:
            empleado.supervisor_id = form.supervisor_id.data
        else:
            empleado.supervisor_id = None

        if form.reset_password.data:
            empleado.set_password(form.password.data)

        db.session.commit()
        flash('Empleado actualizado exitosamente', 'success')
        return redirect(url_for('empleados.detail_empleado', id=empleado.id))
    
    # Establecer valores iniciales
    if empleado.supervisor_id:
        form.supervisor_id.data = empleado.supervisor_id
    else:
        form.supervisor_id.data = 0
    
    return render_template('empleados/edit.html', title='Editar Empleado', form=form, empleado=empleado)