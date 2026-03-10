from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3

app = Flask(__name__)
app.secret_key = 'chave_secreta_isaias_50_anos'

def get_db_connection():
    conn = sqlite3.connect('convidados.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS convidados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            vai_comparecer TEXT NOT NULL,
            qtd_acompanhantes INTEGER DEFAULT 0,
            nomes_acompanhantes TEXT,
            mensagem TEXT,
            checkin INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        nome = request.form['nome']
        vai_comparecer = request.form['vai_comparecer']
        mensagem = request.form.get('mensagem', '')
        
        if vai_comparecer == 'Não':
            qtd_acompanhantes = 0
            nomes_acompanhantes_str = ''
        else:
            qtd_acompanhantes = int(request.form.get('qtd_acompanhantes', 0))
            nomes_acomp = request.form.getlist('nome_acompanhante[]')
            lista_formatada = [n.strip() for n in nomes_acomp if n.strip()]
            nomes_acompanhantes_str = ", ".join(lista_formatada)

        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Trava de Segurança: Verifica se o ID da sessão realmente existe no banco atual
        id_existe = False
        if 'convidado_id' in session:
            check = cursor.execute('SELECT id FROM convidados WHERE id = ?', (session['convidado_id'],)).fetchone()
            if check:
                id_existe = True

        if id_existe:
            # UPDATE: Se o registro existe, apenas atualizamos
            cursor.execute('''
                UPDATE convidados 
                SET nome=?, vai_comparecer=?, qtd_acompanhantes=?, nomes_acompanhantes=?, mensagem=?
                WHERE id=?
            ''', (nome, vai_comparecer, qtd_acompanhantes, nomes_acompanhantes_str, mensagem, session['convidado_id']))
        else:
            # INSERT: Se é novo ou se o banco foi resetado, criamos um registro novo
            cursor.execute('''
                INSERT INTO convidados (nome, vai_comparecer, qtd_acompanhantes, nomes_acompanhantes, mensagem)
                VALUES (?, ?, ?, ?, ?)
            ''', (nome, vai_comparecer, qtd_acompanhantes, nomes_acompanhantes_str, mensagem))
            session['convidado_id'] = cursor.lastrowid
            
        conn.commit()
        conn.close()
        session.pop('editando', None)
        return redirect(url_for('index'))

    # Lógica de renderização
    if 'convidado_id' in session and not session.get('editando'):
        return render_template('index.html', sucesso=True)
        
    convidado = None
    nomes_lista = []
    if 'convidado_id' in session:
        conn = get_db_connection()
        convidado = conn.execute('SELECT * FROM convidados WHERE id = ?', (session['convidado_id'],)).fetchone()
        conn.close()
        if convidado and convidado['nomes_acompanhantes']:
            nomes_lista = [n.strip() for n in convidado['nomes_acompanhantes'].split(',')]

    return render_template('index.html', sucesso=False, convidado=convidado, nomes_lista=nomes_lista)

@app.route('/editar')
def editar():
    if 'convidado_id' in session:
        session['editando'] = True
    return redirect(url_for('index'))

@app.route('/admin')
def admin():
    conn = get_db_connection()
    convidados = conn.execute('SELECT * FROM convidados ORDER BY id DESC').fetchall()
    
    total_confirmados = 0
    total_pessoas = 0
    total_checkin = 0
    
    for c in convidados:
        if c['vai_comparecer'] == 'Sim':
            total_confirmados += 1
            qtd = int(c['qtd_acompanhantes'] or 0)
            total_pessoas += 1 + qtd
            if c['checkin'] == 1:
                total_checkin += 1 + qtd
                
    conn.close()
    return render_template('admin.html', convidados=convidados, total_confirmados=total_confirmados, total_pessoas=total_pessoas, total_checkin=total_checkin)

@app.route('/fazer_checkin/<int:id>')
def fazer_checkin(id):
    conn = get_db_connection()
    conn.execute('UPDATE convidados SET checkin = NOT checkin WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)