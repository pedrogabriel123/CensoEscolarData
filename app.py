from flask import Flask, request, jsonify, abort, g
from models.Usuario import Usuario
from models.InstituicaoEnsino import InstituicaoEnsino
from helpers.data import getInstituicoesEnsino, saveInstituicoesEnsino
from pathlib import Path
import json
import sqlite3


DATABASE = "censoescolar.db"

app = Flask(__name__)

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error):
    db = g.pop('db', None)
    if db is not None:
        db.close()

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / 'data'
USERS_FILE = DATA_DIR / 'usuarios.json'
IES_FILE = DATA_DIR / 'instituicoesensino.json'

def read_json_file(file_path):
    """Lê um arquivo JSON e retorna seu conteúdo."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def write_json_file(file_path, data):
    """Escreve dados em um arquivo JSON."""
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@app.get('/')
def index():
    return {'versao': '2.0.0'}, 200


### Usuarios CRUD (arquivo JSON)


@app.get('/usuarios')
def get_usuarios():
    users = read_json_file(USERS_FILE)
    return jsonify(users), 200


@app.get('/usuarios/<int:uid>')
def get_usuario(uid: int):
    users = read_json_file(USERS_FILE)
    user = next((u for u in users if u.get('id') == uid), None)
    if user is None:
        return {'error': 'Usuario não encontrado'}, 404
    return jsonify(user), 200


@app.post('/usuarios')
def create_usuario():
    data = request.get_json()
    if not data or not data.get('nome') or not data.get('cpf') or not data.get('nascimento'):
        return {'error': 'payload inválido, campos obrigatórios: nome, cpf, nascimento'}, 400

    users = read_json_file(USERS_FILE)
    next_id = max((u.get('id', 0) for u in users), default=0) + 1
    new_user = {'id': next_id, 'nome': data['nome'], 'cpf': data['cpf'], 'nascimento': data['nascimento']}
    users.append(new_user)
    write_json_file(USERS_FILE, users)
    return jsonify(new_user), 201


@app.put('/usuarios/<int:uid>')
def update_usuario(uid: int):
    data = request.get_json()
    if not data:
        return {'error': 'payload inválido'}, 400
    users = read_json_file(USERS_FILE)
    for i, u in enumerate(users):
        if u.get('id') == uid:
            # Atualiza apenas campos permitidos
            for k in ('nome', 'cpf', 'nascimento'):
                if k in data:
                    u[k] = data[k]
            users[i] = u
            write_json_file(USERS_FILE, users)
            return jsonify(u), 200
    return {'error': 'Usuario não encontrado'}, 404


@app.delete('/usuarios/<int:uid>')
def delete_usuario(uid: int):
    users = read_json_file(USERS_FILE)
    new_users = [u for u in users if u.get('id') != uid]
    if len(new_users) == len(users):
        return {'error': 'Usuario não encontrado'}, 404
    write_json_file(USERS_FILE, new_users)
    return '', 204


### Instituições de Ensino CRUD (arquivo JSON)


@app.get('/instituicoesensino')
def list_instituicoes():
    ies = getInstituicoesEnsino()
    ies_json = [ie.to_json() for ie in ies]
    return jsonify(ies_json), 200


@app.get('/instituicoesensino/<codigo>')
def get_instituicao_by_codigo(codigo: str):
    ies = getInstituicoesEnsino()
    ie = next((i for i in ies if str(i.codigo) == str(codigo)), None)
    if ie is None:
        return {'error': 'Instituição não encontrada'}, 404
    return jsonify(ie.to_json()), 200


@app.post('/instituicoesensino')
def create_instituicao():
    data = request.get_json()
    if not data or not data.get('codigo') or not data.get('nome'):
        return {'error': 'payload inválido, campos obrigatórios: codigo, nome'}, 400
    ies = getInstituicoesEnsino()
    # evitar duplicatas por codigo
    if any(str(i.codigo) == str(data['codigo']) for i in ies):
        return {'error': 'Instituição com esse codigo já existe'}, 409
    ie = InstituicaoEnsino.from_json(data)
    ies.append(ie)
    saveInstituicoesEnsino(ies)
    return jsonify(ie.to_json()), 201


@app.put('/instituicoesensino/<codigo>')
def update_instituicao(codigo: str):
    data = request.get_json()
    if not data:
        return {'error': 'payload inválido'}, 400
    ies = getInstituicoesEnsino()
    for i, inst in enumerate(ies):
        if str(inst.codigo) == str(codigo):
            # Atualiza campos permissíveis
            for k in ('nome', 'co_uf', 'co_municipio', 'qt_mat_bas', 'qt_mat_prof', 'qt_mat_eja', 'qt_mat_esp'):
                if k in data:
                    setattr(inst, k, data[k])
            ies[i] = inst
            saveInstituicoesEnsino(ies)
            return jsonify(inst.to_json()), 200
    return {'error': 'Instituição não encontrada'}, 404


@app.delete('/instituicoesensino/<codigo>')
def delete_instituicao(codigo: str):
    ies = getInstituicoesEnsino()
    new_ies = [i for i in ies if str(i.codigo) != str(codigo)]
    if len(new_ies) == len(ies):
        return {'error': 'Instituição não encontrada'}, 404
    saveInstituicoesEnsino(new_ies)
    return '', 204


### Rotas SQLite

@app.get('/sqlite/usuarios')
def get_sqlite_usuarios():
    db = get_db()
    cursor = db.cursor()
    usuarios = cursor.execute('SELECT * FROM tb_usuario').fetchall()
    return jsonify([dict(usuario) for usuario in usuarios]), 200

@app.get('/sqlite/usuarios/<int:id>')
def get_sqlite_usuario(id):
    db = get_db()
    cursor = db.cursor()
    usuario = cursor.execute('SELECT * FROM tb_usuario WHERE id = ?', (id,)).fetchone()
    if usuario is None:
        return {'error': 'Usuário não encontrado'}, 404
    return jsonify(dict(usuario)), 200

@app.get('/sqlite/instituicoes')
def get_sqlite_instituicoes():
    db = get_db()
    cursor = db.cursor()
    # Parâmetros de paginação
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 100))
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 500:
            per_page = 100
    except Exception:
        page = 1
        per_page = 100
    offset = (page - 1) * per_page
    # Consulta paginada
    instituicoes = cursor.execute(
        'SELECT * FROM tb_instituicao LIMIT ? OFFSET ?', (per_page, offset)
    ).fetchall()
    # Total de registros
    total = cursor.execute('SELECT COUNT(*) FROM tb_instituicao').fetchone()[0]
    return jsonify({
        'instituicoes': [dict(inst) for inst in instituicoes],
        'page': page,
        'per_page': per_page,
        'total': total,
        'total_pages': (total // per_page) + (1 if total % per_page else 0)
    }), 200

@app.get('/sqlite/instituicoes/<int:id>')
def get_sqlite_instituicao(id):
    db = get_db()
    cursor = db.cursor()
    instituicao = cursor.execute('SELECT * FROM tb_instituicao WHERE id = ?', (id,)).fetchone()
    if instituicao is None:
        return {'error': 'Instituição não encontrada'}, 404
    return jsonify(dict(instituicao)), 200

@app.post('/sqlite/usuarios')
def create_sqlite_usuario():
    data = request.get_json()
    if not data or not data.get('nome') or not data.get('cpf') or not data.get('nascimento'):
        return {'error': 'payload inválido, campos obrigatórios: nome, cpf, nascimento'}, 400
    
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(
            'INSERT INTO tb_usuario (nome, cpf, nascimento) VALUES (?, ?, ?)',
            (data['nome'], data['cpf'], data['nascimento'])
        )
        db.commit()
        new_id = cursor.lastrowid
        new_usuario = cursor.execute('SELECT * FROM tb_usuario WHERE id = ?', (new_id,)).fetchone()
        return jsonify(dict(new_usuario)), 201
    except Exception as e:
        return {'error': f'Erro ao criar usuário: {str(e)}'}, 500

@app.put('/sqlite/usuarios/<int:id>')
def update_sqlite_usuario(id):
    data = request.get_json()
    if not data:
        return {'error': 'payload inválido'}, 400
    
    db = get_db()
    cursor = db.cursor()
    
    # Verifica se o usuário existe
    usuario = cursor.execute('SELECT * FROM tb_usuario WHERE id = ?', (id,)).fetchone()
    if usuario is None:
        return {'error': 'Usuário não encontrado'}, 404
    
    # Atualiza apenas campos permitidos
    updates = []
    values = []
    for k in ('nome', 'cpf', 'nascimento'):
        if k in data:
            updates.append(f'{k} = ?')
            values.append(data[k])
    
    if not updates:
        return {'error': 'Nenhum campo válido para atualizar'}, 400
    
    values.append(id)
    cursor.execute(f'UPDATE tb_usuario SET {", ".join(updates)} WHERE id = ?', values)
    db.commit()
    
    updated_usuario = cursor.execute('SELECT * FROM tb_usuario WHERE id = ?', (id,)).fetchone()
    return jsonify(dict(updated_usuario)), 200

@app.delete('/sqlite/usuarios/<int:id>')
def delete_sqlite_usuario(id):
    db = get_db()
    cursor = db.cursor()
    
    # Verifica se o usuário existe
    usuario = cursor.execute('SELECT * FROM tb_usuario WHERE id = ?', (id,)).fetchone()
    if usuario is None:
        return {'error': 'Usuário não encontrado'}, 404
    
    cursor.execute('DELETE FROM tb_usuario WHERE id = ?', (id,))
    db.commit()
    return '', 204

@app.post('/sqlite/instituicoes')
def create_sqlite_instituicao():
    data = request.get_json()
    if not data or not data.get('codigo') or not data.get('nome'):
        return {'error': 'payload inválido, campos obrigatórios: codigo, nome'}, 400
    
    db = get_db()
    cursor = db.cursor()
    
    # Verifica se já existe instituição com esse código
    exists = cursor.execute('SELECT id FROM tb_instituicao WHERE codigo = ?', (data['codigo'],)).fetchone()
    if exists:
        return {'error': 'Instituição com esse código já existe'}, 409
    
    try:
        cursor.execute(
            'INSERT INTO tb_instituicao (codigo, nome, co_uf, co_municipio, qt_mat_bas, qt_mat_prof, qt_mat_esp) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (
                data['codigo'],
                data['nome'],
                data.get('co_uf', 0),
                data.get('co_municipio', 0),
                data.get('qt_mat_bas', 0),
                data.get('qt_mat_prof', 0),
                data.get('qt_mat_esp', 0)
            )
        )
        db.commit()
        new_id = cursor.lastrowid
        new_instituicao = cursor.execute('SELECT * FROM tb_instituicao WHERE id = ?', (new_id,)).fetchone()
        return jsonify(dict(new_instituicao)), 201
    except Exception as e:
        return {'error': f'Erro ao criar instituição: {str(e)}'}, 500

@app.put('/sqlite/instituicoes/<int:id>')
def update_sqlite_instituicao(id):
    data = request.get_json()
    if not data:
        return {'error': 'payload inválido'}, 400
    
    db = get_db()
    cursor = db.cursor()
    
    # Verifica se a instituição existe
    instituicao = cursor.execute('SELECT * FROM tb_instituicao WHERE id = ?', (id,)).fetchone()
    if instituicao is None:
        return {'error': 'Instituição não encontrada'}, 404
    
    # Atualiza apenas campos permitidos
    updates = []
    values = []
    for k in ('codigo', 'nome', 'co_uf', 'co_municipio', 'qt_mat_bas', 'qt_mat_prof', 'qt_mat_esp'):
        if k in data:
            updates.append(f'{k} = ?')
            values.append(data[k])
    
    if not updates:
        return {'error': 'Nenhum campo válido para atualizar'}, 400
    
    values.append(id)
    cursor.execute(f'UPDATE tb_instituicao SET {", ".join(updates)} WHERE id = ?', values)
    db.commit()
    
    updated_instituicao = cursor.execute('SELECT * FROM tb_instituicao WHERE id = ?', (id,)).fetchone()
    return jsonify(dict(updated_instituicao)), 200

@app.delete('/sqlite/instituicoes/<int:id>')
def delete_sqlite_instituicao(id):
    db = get_db()
    cursor = db.cursor()
    
    # Verifica se a instituição existe
    instituicao = cursor.execute('SELECT * FROM tb_instituicao WHERE id = ?', (id,)).fetchone()
    if instituicao is None:
        return {'error': 'Instituição não encontrada'}, 404
    
    cursor.execute('DELETE FROM tb_instituicao WHERE id = ?', (id,))
    db.commit()
    return '', 204


if __name__ == '__main__':
    # Permite executar `python app.py` para iniciar o servidor em modo de desenvolvimento
    app.run(debug=True)
