from flask import Flask, request, jsonify, abort, g
from models.Usuario import Usuario
from models.InstituicaoEnsino import InstituicaoEnsino
from helpers.data import getInstituicoesEnsino, saveInstituicoesEnsino
from helpers.database import get_conn
from helpers.application import app
from pathlib import Path
import json
import psycopg2
import logging

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / 'data'
USERS_FILE = DATA_DIR / 'usuarios.json'
IES_FILE = DATA_DIR / 'instituicoesensino.json'

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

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

def row_to_dict(cursor, row):
    """Converte uma linha do cursor PostgreSQL em dicionário."""
    if row is None:
        return None
    columns = [desc[0] for desc in cursor.description]
    return dict(zip(columns, row))

def rows_to_dict(cursor, rows):
    """Converte múltiplas linhas do cursor PostgreSQL em lista de dicionários."""
    columns = [desc[0] for desc in cursor.description]
    return [dict(zip(columns, row)) for row in rows]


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


### Rotas PostgreSQL


@app.get('/postgres/usuarios')
def get_postgres_usuarios():
    try:
        db = get_conn()
        cursor = db.cursor()
        cursor.execute('SELECT * FROM tb_usuario')
        usuarios = cursor.fetchall()
        return jsonify(rows_to_dict(cursor, usuarios)), 200
    except psycopg2.Error as e:
        logging.error(f'Erro PostgreSQL: {e}')
        return {'error': 'Erro ao buscar usuários'}, 500


@app.get('/postgres/usuarios/<int:id>')
def get_postgres_usuario(id):
    try:
        db = get_conn()
        cursor = db.cursor()
        cursor.execute('SELECT * FROM tb_usuario WHERE id = %s', (id,))
        usuario = cursor.fetchone()
        if usuario is None:
            return {'error': 'Usuário não encontrado'}, 404
        return jsonify(row_to_dict(cursor, usuario)), 200
    except psycopg2.Error as e:
        logging.error(f'Erro PostgreSQL: {e}')
        return {'error': 'Erro ao buscar usuário'}, 500


@app.get('/postgres/instituicoes')
def get_postgres_instituicoes():
    try:
        db = get_conn()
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
        cursor.execute('SELECT * FROM tb_instituicao LIMIT %s OFFSET %s', (per_page, offset))
        columns = [desc[0] for desc in cursor.description]
        instituicoes = cursor.fetchall()
        instituicoes_dict = [dict(zip(columns, row)) for row in instituicoes]

        # Total de registros
        cursor.execute('SELECT COUNT(*) FROM tb_instituicao')
        total = cursor.fetchone()[0]
        
        return jsonify({
            'instituicoes': instituicoes_dict,
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': (total // per_page) + (1 if total % per_page else 0)
        }), 200
    except psycopg2.Error as e:
        logging.error(f'Erro PostgreSQL: {e}')
        return {'error': 'Erro ao buscar instituições'}, 500


@app.get('/postgres/instituicoes/<int:id>')
def get_postgres_instituicao(id):
    try:
        db = get_conn()
        cursor = db.cursor()
        cursor.execute('SELECT * FROM tb_instituicao WHERE id = %s', (id,))
        instituicao = cursor.fetchone()
        if instituicao is None:
            return {'error': 'Instituição não encontrada'}, 404
        return jsonify(row_to_dict(cursor, instituicao)), 200
    except psycopg2.Error as e:
        logging.error(f'Erro PostgreSQL: {e}')
        return {'error': 'Erro ao buscar instituição'}, 500


@app.get('/postgres/ranking/<int:ano>')
def get_ranking_por_ano(ano):
    """Retorna ranking das top 10 instituições por ano"""
    
    if ano < 2022 or ano > 2024:
        logging.warning(f'Ano inválido solicitado: {ano}')
        return {'error': 'Ano deve estar entre 2022 e 2024'}, 400
    
    logging.info(f'Buscando ranking para o ano {ano}')
    
    try:
        db = get_conn()
        cursor = db.cursor()
        
        cursor.execute('''
            SELECT 
                no_entidade,
                co_entidade,
                no_uf,
                sg_uf,
                co_uf,
                no_municipio,
                co_municipio,
                no_mesorregiao,
                co_mesorregiao,
                no_microrregiao,
                co_microrregiao,
                nu_ano_censo,
                no_regiao,
                co_regiao,
                qt_mat_bas,
                qt_mat_prof,
                qt_mat_eja,
                qt_mat_esp,
                qt_mat_fund,
                qt_mat_inf,
                qt_mat_med,
                qt_mat_zr_na,
                qt_mat_zr_rur,
                qt_mat_zr_urb,
                qt_mat_total
            FROM tb_instituicao_ranking
            WHERE nu_ano_censo = %s
            ORDER BY qt_mat_total DESC
            LIMIT 10
        ''', (ano,))
        
        ranking = cursor.fetchall()
        
        if not ranking:
            logging.info(f'Nenhum dado encontrado para o ano {ano}')
            return {'error': f'Nenhum dado encontrado para o ano {ano}'}, 404
        
        # Converter para dicionário e adicionar posição
        resultado = []
        columns = [desc[0] for desc in cursor.description]
        for posicao, row in enumerate(ranking, start=1):
            item = dict(zip(columns, row))
            item['nu_ranking'] = posicao
            resultado.append(item)
        
        logging.info(f'Ranking retornado com sucesso: {len(resultado)} instituições')
        return jsonify(resultado), 200
    
    except psycopg2.Error as e:
        logging.error(f'Erro PostgreSQL: {e}')
        return {'error': 'Erro interno ao buscar ranking'}, 500


if __name__ == '__main__':
    app.run(debug=True)