# FlaskApp-2025 - Sistema de Censo Escolar

API Flask para gerenciamento de dados do Censo Escolar 2023 (Educação Básica).

## 🚀 Funcionalidades

- CRUD de usuários (JSON)
- CRUD de instituições de ensino (JSON)
- Consulta paginada de dados do SQLite
- Endpoints para usuários e instituições do banco SQLite

## 📋 Pré-requisitos

- Python 3.8+
- pip

## 🔧 Instalação

1. Clone o repositório:
```bash
git clone <seu-repositorio>
cd FlaskApp-2025
```

2. Crie e ative o ambiente virtual:
```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux/Mac:
source .venv/bin/activate
```

3. Instale as dependências:
```bash
pip install -r requirements.txt
```

## 📊 Configuração dos Dados

### Opção 1: Usar o banco já populado (Recomendado)
O arquivo `censoescolar.db` já contém os dados do Censo Escolar 2023 e está pronto para uso.

### Opção 2: Refazer a carga de dados
Se precisar recarregar os dados do CSV:

1. Baixe o arquivo de microdados do INEP:
   - Acesse: https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-escolar
   - Baixe o arquivo `microdados_ed_basica_2023.csv`
   - Coloque na raiz do projeto

2. Inicialize o banco de dados:
```bash
python initdb.py
```

3. Execute o script de carga:
```bash
python leituracsv.py
```

## ▶️ Executando a aplicação

```bash
python app.py
```

A API estará disponível em: `http://localhost:5000`

Ou use o Flask CLI:
```bash
flask run --debug
```

## 📡 Endpoints

### Geral
- `GET /` - Retorna versão da API

### Usuários (JSON)
- `GET /usuarios` - Lista todos os usuários
- `GET /usuarios/<id>` - Busca usuário por ID
- `POST /usuarios` - Cria novo usuário
- `PUT /usuarios/<id>` - Atualiza usuário
- `DELETE /usuarios/<id>` - Remove usuário

### Instituições de Ensino (JSON)
- `GET /instituicoesensino` - Lista todas as instituições
- `GET /instituicoesensino/<codigo>` - Busca instituição por código
- `POST /instituicoesensino` - Cria nova instituição
- `PUT /instituicoesensino/<codigo>` - Atualiza instituição
- `DELETE /instituicoesensino/<codigo>` - Remove instituição

### SQLite (Banco de Dados)
- `GET /sqlite/usuarios` - Lista todos os usuários do banco
- `GET /sqlite/usuarios/<id>` - Busca usuário por ID no banco
- `GET /sqlite/instituicoes` - Lista instituições com paginação
  - Parâmetros opcionais:
    - `page` (padrão: 1) - Número da página
    - `per_page` (padrão: 100, máximo: 500) - Registros por página
  - Exemplo: `/sqlite/instituicoes?page=2&per_page=50`
- `GET /sqlite/instituicoes/<id>` - Busca instituição por ID no banco

## 📝 Exemplo de uso (Paginação)

```bash
# Primeira página (100 registros)
GET http://localhost:5000/sqlite/instituicoes

# Segunda página com 50 registros
GET http://localhost:5000/sqlite/instituicoes?page=2&per_page=50

# Resposta inclui metadados de paginação
{
  "instituicoes": [...],
  "page": 2,
  "per_page": 50,
  "total": 180000,
  "total_pages": 3600
}
```

## 🗂️ Estrutura do Projeto

```
FlaskApp-2025/
├── app.py                          # Aplicação Flask principal
├── initdb.py                       # Script de inicialização do BD
├── leituracsv.py                   # Script de carga do CSV
├── schema.sql                      # Esquema do banco de dados
├── requirements.txt                # Dependências Python
├── censoescolar.db                 # Banco SQLite (populado)
├── models/                         # Modelos de dados
│   ├── Usuario.py
│   └── InstituicaoEnsino.py
├── helpers/                        # Funções auxiliares
│   └── data/
└── data/                           # Arquivos JSON
    ├── usuarios.json
    └── instituicoesensino.json
```

## 🛠️ Tecnologias

- Flask
- SQLite3
- Python CSV

## 📄 Observações

- O arquivo CSV original (`microdados_ed_basica_2023.csv`) não está incluído no repositório devido ao seu tamanho (>100MB)
- O banco de dados SQLite já está populado e pronto para uso
- A paginação é recomendada para consultas com grandes volumes de dados

## 👨‍💻 Autor

Desenvolvido como projeto acadêmico para a disciplina de Programação Web 2.
