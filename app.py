from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime, timedelta
import random

app = Flask(__name__)
app.secret_key = "biblioteca123"

# --- Datos en memoria ---
alumnos = []  # Lista de diccionarios de alumnos
libros = []   # Lista de diccionarios de libros
prestamos = []  # Lista de diccionarios de préstamos

# Función para generar número de socio y carnet
def generar_numero_socio():
    return str(random.randint(10000, 99999))

def generar_carnet():
    return "C-" + str(random.randint(1000, 9999))

# Página inicial redirige a registro
@app.route('/')
def home():
    return redirect(url_for('registro'))

# Registro de alumno
@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        dni = request.form.get('dni')
        certificado = request.form.get('certificado')
        if not nombre or not dni or not certificado:
            flash("Todos los campos son obligatorios.", "error")
            return redirect(url_for('registro'))

        # Validar DNI único
        if any(a['dni'] == dni for a in alumnos):
            flash("DNI ya registrado.", "error")
            return redirect(url_for('registro'))

        numero_socio = generar_numero_socio()
        carnet = generar_carnet()

        alumno = {
            "id": len(alumnos)+1,
            "nombre": nombre,
            "dni": dni,
            "certificado": certificado,
            "numero_socio": numero_socio,
            "carnet": carnet,
            "suspendido": False,
            "fecha_suspension": None
        }
        alumnos.append(alumno)
        flash(f"Alumno registrado correctamente. Número de socio: {numero_socio}, Carnet: {carnet}", "success")
        return redirect(url_for('login'))

    return render_template('registro.html')

# Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        dni = request.form.get('dni')
        if not dni:
            flash("Ingrese su DNI.", "error")
            return redirect(url_for('login'))

        alumno = next((a for a in alumnos if a['dni']==dni), None)
        if alumno:
            return redirect(url_for('bienvenida', alumno_id=alumno['id']))
        else:
            flash("DNI no registrado.", "error")
            return redirect(url_for('login'))

    return render_template('login.html')

# Bienvenida
@app.route('/bienvenida')
def bienvenida():
    return render_template('bienvenida.html', alumnos=alumnos, libros=libros)

# Registrar libro
@app.route('/registrar_libro', methods=['GET', 'POST'])
def registrar_libro():
    if request.method == 'POST':
        titulo = request.form.get('titulo')
        autor = request.form.get('autor')
        estado = request.form.get('estado')
        cantidad = request.form.get('cantidad')
        if not titulo or not autor or not estado or not cantidad:
            flash("Todos los campos son obligatorios.", "error")
            return redirect(url_for('registrar_libro'))

        libro = {
            "id": len(libros)+1,
            "titulo": titulo,
            "autor": autor,
            "estado": estado.lower(),
            "cantidad": int(cantidad)
        }
        libros.append(libro)
        flash("Libro registrado correctamente.", "success")
        return redirect(url_for('registrar_libro'))

    return render_template('registrar_libro.html', libros=libros)

# Préstamo de libro
@app.route('/prestar_libro', methods=['GET','POST'])
def prestar_libro():
    if request.method == 'POST':
        alumno_id = int(request.form.get('alumno_id'))
        libro_id = int(request.form.get('libro_id'))

        alumno = next((a for a in alumnos if a['id']==alumno_id), None)
        if not alumno:
            flash("Alumno no encontrado.", "error")
            return redirect(url_for('prestar_libro'))
        if alumno['suspendido']:
            flash("Alumno suspendido, no puede pedir préstamos.", "error")
            return redirect(url_for('prestar_libro'))

        vigentes = sum(1 for p in prestamos if p['alumno_id']==alumno_id and p['estado']=='vigente')
        if vigentes >= 3:
            flash("Alumno tiene 3 préstamos vigentes, no puede solicitar más.", "error")
            return redirect(url_for('prestar_libro'))

        libro = next((l for l in libros if l['id']==libro_id), None)
        if not libro:
            flash("Libro no encontrado.", "error")
            return redirect(url_for('prestar_libro'))
        if libro['estado'] != "bueno" or libro['cantidad'] < 1:
            flash("Libro no disponible para préstamo.", "error")
            return redirect(url_for('prestar_libro'))

        fecha_prestamo = datetime.now()
        fecha_devolucion = fecha_prestamo + timedelta(days=15)

        prestamos.append({
            "id": len(prestamos)+1,
            "alumno_id": alumno_id,
            "libro_id": libro_id,
            "fecha_prestamo": fecha_prestamo,
            "fecha_devolucion": fecha_devolucion,
            "fecha_devuelto": None,
            "estado": "vigente"
        })
        libro['cantidad'] -= 1
        flash("Préstamo registrado correctamente.", "success")

    return render_template('prestar_libro.html', alumnos=alumnos, libros=libros, prestamos=prestamos)

# Devolver libro
@app.route('/devolver_libro', methods=['GET','POST'])
def devolver_libro():
    if request.method == 'POST':
        prestamo_id = int(request.form.get('prestamo_id'))
        prestamo = next((p for p in prestamos if p['id']==prestamo_id and p['estado']=='vigente'), None)
        if not prestamo:
            flash("Préstamo no encontrado o ya devuelto.", "error")
            return redirect(url_for('devolver_libro'))

        alumno = next((a for a in alumnos if a['id']==prestamo['alumno_id']), None)
        libro = next((l for l in libros if l['id']==prestamo['libro_id']), None)
        fecha_actual = datetime.now()
        estado = "devuelto"

        if fecha_actual > prestamo['fecha_devolucion']:
            estado = "vencido"
            alumno['suspendido'] = True
            alumno['fecha_suspension'] = fecha_actual + timedelta(days=15)

        prestamo['fecha_devuelto'] = fecha_actual
        prestamo['estado'] = estado
        libro['cantidad'] += 1
        flash("Devolución registrada correctamente.", "success")

    return render_template('devolver_libro.html', alumnos=alumnos, libros=libros, prestamos=prestamos)

if __name__ == '__main__':
    app.run(debug=True)
