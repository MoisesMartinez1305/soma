from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import Ubicacion
from datetime import datetime

bp = Blueprint('ubicaciones', __name__)

@bp.route('/registrar', methods=['GET', 'POST'])
@login_required
def registrar_ubicacion():
    if request.method == 'POST':
        data = request.get_json()
        latitud = data.get('latitud')
        longitud = data.get('longitud')
        tipo = data.get('tipo')  # 'entrada' o 'salida'
        
        if not latitud or not longitud or not tipo:
            return jsonify({'error': 'Datos incompletos'}), 400
        
        # Registrar la ubicación
        ubicacion = Ubicacion(
            empleado_id=current_user.id,
            latitud=latitud,
            longitud=longitud,
            tipo=tipo,
            fecha_hora=datetime.utcnow()
        )
        
        db.session.add(ubicacion)
        db.session.commit()
        
        return jsonify({'message': 'Ubicación registrada exitosamente'})
    
    # Verificar si ya registró entrada hoy
    hoy = datetime.utcnow().date()
    entrada_hoy = Ubicacion.query.filter_by(
        empleado_id=current_user.id, 
        tipo='entrada',
        fecha_hora=hoy
    ).first()
    
    salida_hoy = Ubicacion.query.filter_by(
        empleado_id=current_user.id, 
        tipo='salida',
        fecha_hora=hoy
    ).first()
    
    return render_template('ubicaciones/registrar.html', 
                          title='Registrar Ubicación',
                          entrada_registrada=entrada_hoy is not None,
                          salida_registrada=salida_hoy is not None)