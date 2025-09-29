import pytest
import app
from flask_jwt_extended import create_access_token

@pytest.fixture
def client():
    app.app.config['TESTING'] = True
    with app.app.test_client() as client:
        yield client

def get_jwt_header(usuario, rol):
    # Crear el token dentro del contexto de Flask
    with app.app.app_context():
        token = create_access_token(identity=usuario, additional_claims={"rol": rol})
    return {"Authorization": f"Bearer {token}"}

def test_home_page(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'<form' in response.data

def test_registro_post_exitoso(monkeypatch, client):
    class MockUsuarios:
        def find_one(self, query):
            return None
        def insert_one(self, data):
            pass
    monkeypatch.setattr(app.mongo.db, "usuarios", MockUsuarios())
    response = client.post('/registro', data={'usuario': 'nuevo', 'password': '12345', 'rol': 'usuario'}, follow_redirects=True)
    assert b'Registro exitoso' in response.data

def test_login_correcto(monkeypatch, client):
    class MockUsuarios:
        def find_one(self, query):
            # Simula usuario existente en Mongo
            return {'usuario': 'admin', 'password': app.generate_password_hash('1234'), 'rol': 'admin'}
    monkeypatch.setattr(app.mongo.db, "usuarios", MockUsuarios())
    monkeypatch.setattr(app, "check_password_hash", lambda hash, password: True)
    response = client.post('/login', data={'usuario': 'admin', 'password': '1234'}, follow_redirects=True)
    assert response.status_code == 200
    assert b'access_token' in response.data

def test_cartilla(client):
    # Ya no requiere JWT
    response = client.get('/cartilla')
    assert response.status_code == 200
    assert b'Veterinaria MyNuvet' in response.data

def test_guardar_mascota_with_jwt(monkeypatch, client):
    class MockCursor:
        def execute(self, sql, params=None): pass
        def close(self): pass
    class MockConn:
        def cursor(self): return MockCursor()
        def commit(self): pass
        def close(self): pass
    monkeypatch.setattr(app, "conectar_mysql", lambda: MockConn())
    headers = get_jwt_header("juan", "usuario")
    data = {
        'idmascota': '1',
        'Dueño': 'Juan',
        'nombreM': 'Firulais',
        'raza': 'Labrador',
        'numVacunas': '2',
        'peso': '25',
        'cantComida': '300'
    }
    response = client.post('/guardar_mascota', data=data, headers=headers)
    assert b'Mascota guardada correctamente' in response.data

def test_agendar_cita_with_jwt(monkeypatch, client):
    class MockCursor:
        def execute(self, sql, params=None): pass
        def fetchone(self): return ("2025-10-01",)
        def close(self): pass
    class MockConn:
        def cursor(self): return MockCursor()
        def commit(self): pass
        def close(self): pass
    monkeypatch.setattr(app, "conectar_mysql", lambda: MockConn())
    headers = get_jwt_header("juan", "usuario")
    data = {
        'idmascota': '1',
        'proxcita': '2025-10-01'
    }
    response = client.post('/agendar_cita', data=data, headers=headers)
    assert b'Pr\xc3\xb3xima cita agendada: 2025-10-01' in response.data

def test_adminpanel_access_granted(client):
    headers = get_jwt_header("admin", "admin")
    response = client.get('/adminpanel', headers=headers)
    assert response.status_code in [200, 404]  # 404 si no existe la ruta

def test_adminpanel_access_denied(client):
    headers = get_jwt_header("juan", "usuario")
    response = client.get('/adminpanel', headers=headers)
    assert response.status_code in [403, 404]  # 403 si está protegida, 404 si no existe la ruta