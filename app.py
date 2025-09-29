from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_pymongo import PyMongo
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity, get_jwt
import mysql.connector
from datetime import timedelta

app = Flask(__name__)
app.secret_key = "tu_clave_secreta"
app.config["JWT_SECRET_KEY"] = "jwt_super_clave"
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)
jwt = JWTManager(app)

# --------- Conexión MongoDB para login/registro ----------
app.config["MONGO_URI"] = "mongodb://localhost:27017/veterinariaDB"
mongo = PyMongo(app)

def conectar_mysql():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="vete1234@321",
        database="veterinariaDB",
        port=3306
    )

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        usuario = request.form['usuario']
        password = request.form['password']
        rol = request.form.get('rol', 'usuario')  # Por defecto 'usuario'

        if mongo.db.usuarios.find_one({"usuario": usuario}):
            return "El usuario ya existe"

        hash_pass = generate_password_hash(password)
        mongo.db.usuarios.insert_one({
            "usuario": usuario,
            "password": hash_pass,
            "rol": rol
        })
        return "Registro exitoso, ahora puedes iniciar sesión"
    return render_template('registro.html')

@app.route('/login', methods=['POST'])
def login():
    usuario = request.form['usuario']
    password = request.form['password']

    user = mongo.db.usuarios.find_one({"usuario": usuario})
    if user and check_password_hash(user['password'], password):
        access_token = create_access_token(
            identity=usuario,
            additional_claims={"rol": user.get("rol", "usuario")}
        )
        return jsonify(access_token=access_token, rol=user.get("rol", "usuario"))
    else:
        return jsonify(msg="Credenciales incorrectas"), 401

@app.route('/cartilla')
def cartilla():
    return render_template('cartilla_cita_Version3.html')

@app.route('/guardar_mascota', methods=['POST'])
@jwt_required()
def guardar_mascota():
    usuario = get_jwt_identity()
    rol = get_jwt()["rol"]
    data = request.form
    conn = conectar_mysql()
    cursor = conn.cursor()
    sql = """INSERT INTO Cartilla (idmascota, Dueño, nombreM, raza, numVacunas, peso, cantComida, Citasprev, proxcita)
             VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
    cursor.execute(sql, (
        data['idmascota'], data['Dueño'], data['nombreM'], data['raza'],
        data['numVacunas'], data['peso'], data['cantComida'], False, None
    ))
    conn.commit()
    cursor.close()
    conn.close()
    return "Mascota guardada correctamente"

@app.route('/agendar_cita', methods=['POST'])
@jwt_required()
def agendar_cita():
    usuario = get_jwt_identity()
    rol = get_jwt()["rol"]
    idmascota = request.form['idmascota']
    proxcita = request.form['proxcita']
    conn = conectar_mysql()
    cursor = conn.cursor()
    sql = """UPDATE Cartilla SET Citasprev = %s, proxcita = %s WHERE idmascota = %s"""
    cursor.execute(sql, (True, proxcita, idmascota))
    conn.commit()
    cursor.execute("SELECT proxcita FROM Cartilla WHERE idmascota = %s", (idmascota,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    if result and result[0]:
        return f"Próxima cita agendada: {result[0]}"
    else:
        return "No hay cita agendada"

@app.route('/')
def home():
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('usuario', None)
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)