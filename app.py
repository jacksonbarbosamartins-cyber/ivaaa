import streamlit as st
import pandas as pd
import sqlite3
from io import BytesIO
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
import plotly.express as px
import json
import os

# --------------------------------------------------------------
#   CONFIGURAÇÃO BASE DO SISTEMA
# --------------------------------------------------------------

st.set_page_config(page_title="Sistema Contábil - Folha e DRE", layout="wide")

def init_db():
    conn = sqlite3.connect("folha.db")
    cur = conn.cursor()

    # Tabela de funcionários
    cur.execute("""
        CREATE TABLE IF NOT EXISTS funcionarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT,
            cargo TEXT,
            salario REAL,
            admissao TEXT,
            vale_transporte REAL,
            vale_refeicao REAL,
            inss REAL
        )
    """)

    # Tabela de eventos de folha
    cur.execute("""
        CREATE TABLE IF NOT EXISTS folha (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            funcionario_id INTEGER,
            data TEXT,
            salario REAL,
            inss REAL,
            fgts REAL,
            beneficios REAL,
            descontos REAL,
            salario_liquido REAL,
            FOREIGN KEY(funcionario_id) REFERENCES funcionarios(id)
        )
    """)

    # Tabela DRE
    cur.execute("""
        CREATE TABLE IF NOT EXISTS dre (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT,
            receita REAL,
            cpv REAL,
            despesas_operacionais REAL,
            impostos REAL,
            lucro REAL
        )
    """)

    conn.commit()
    conn.close()

init_db()

# --------------------------------------------------------------
#   FUNÇÕES DE UTILIDADE
# --------------------------------------------------------------

def gerar_pdf(dados, nome_arquivo="holerite.pdf"):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)

    estilo = ParagraphStyle(name="Base", fontSize=10)
    elementos = [Paragraph("<b>Holerite - Sistema Contábil</b>", estilo), Spacer(1, 12)]

    tabela = Table(dados, colWidths=[80*mm, 80*mm])
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ]))

    elementos.append(tabela)
    doc.build(elementos)

    buffer.seek(0)
    return buffer

# --------------------------------------------------------------
#   INTERFACE
# --------------------------------------------------------------

menu = st.sidebar.selectbox(
    "📌 Menu Principal",
    ["Cadastro de Funcionários", "Folha de Pagamento", "DRE", "Direitos Trabalhistas", "Resumo Previdência", "Sobre o Sistema"]
)

# --------------------------------------------------------------
#   CADASTRO DE FUNCIONÁRIOS
# --------------------------------------------------------------

if menu == "Cadastro de Funcionários":
    st.title("📋 Cadastro de Funcionários")

    nome = st.text_input("Nome do funcionário")
    cargo = st.text_input("Cargo")
    salario = st.number_input("Salário base", min_value=0.0)
    admissao = st.date_input("Data de admissão")
    vt = st.number_input("Vale transporte", min_value=0.0)
    vr = st.number_input("Vale refeição", min_value=0.0)
    inss = salario * 0.08

    if st.button("Salvar Cadastro"):
        conn = sqlite3.connect("folha.db")
        cur = conn.cursor()
        cur.execute("INSERT INTO funcionarios (nome, cargo, salario, admissao, vale_transporte, vale_refeicao, inss) VALUES (?, ?, ?, ?, ?, ?, ?)", 
                    (nome, cargo, salario, admissao.strftime('%Y-%m-%d'), vt, vr, inss))
        conn.commit()
        conn.close()
        st.success("Funcionário cadastrado com sucesso!")

# --------------------------------------------------------------
#   FOLHA DE PAGAMENTO
# --------------------------------------------------------------

elif menu == "Folha de Pagamento":
    st.title("💰 Folha de Pagamento")

    conn = sqlite3.connect("folha.db")
    df_func = pd.read_sql_query("SELECT * FROM funcionarios", conn)

    funcionario = st.selectbox("Selecione o funcionário", df_func["nome"].tolist())

    if funcionario:
        info = df_func[df_func["nome"] == funcionario].iloc[0]
        st.write(f"### Salário base: R$ {info['salario']:.2f}")

        beneficios = info['vale_transporte'] + info['vale_refeicao']
        descontos = info['inss']
        fgts = info['salario'] * 0.08
        liquido = info['salario'] + beneficios - descontos

        if st.button("Gerar Holerite PDF"):
            dados = [
                ["Funcionário", funcionario],
                ["Cargo", info['cargo']],
                ["Salário base", f"R$ {info['salario']:.2f}"],
                ["Vale Transporte", f"R$ {info['vale_transporte']:.2f}"],
                ["Vale Refeição", f"R$ {info['vale_refeicao']:.2f}"],
                ["FGTS", f"R$ {fgts:.2f}"],
                ["INSS", f"R$ {info['inss']:.2f}"],
                ["Salário Líquido", f"R$ {liquido:.2f}"],
            ]

            pdf = gerar_pdf(dados)
            st.download_button("📄 Baixar Holerite PDF", data=pdf, file_name="holerite.pdf")

    conn.close()

# --------------------------------------------------------------
#   DRE
# --------------------------------------------------------------

elif menu == "DRE":
    st.title("📊 Demonstração do Resultado do Exercício")

    receita = st.number_input("Receita Bruta", min_value=0.0)
    cpv = st.number_input("CPV - Custo dos Produtos Vendidos", min_value=0.0)
    despesas = st.number_input("Despesas Operacionais", min_value=0.0)
    impostos = st.number_input("Impostos", min_value=0.0)

    lucro = receita - cpv - despesas - impostos

    if st.button("Salvar DRE"):
        conn = sqlite3.connect("folha.db")
        cur = conn.cursor()
        cur.execute("INSERT INTO dre (data, receita, cpv, despesas_operacionais, impostos, lucro) VALUES (?, ?, ?, ?, ?, ?)",
                    (datetime.now().strftime('%Y-%m-%d'), receita, cpv, despesas, impostos, lucro))
        conn.commit()
        conn.close()
        st.success("DRE salva com sucesso!")

    st.subheader("📈 Resultado:")
    st.metric("Lucro Final", f"R$ {lucro:.2f}")

# --------------------------------------------------------------
#   DIREITOS TRABALHISTAS
# --------------------------------------------------------------

elif menu == "Direitos Trabalhistas":
    st.title("⚖️ Direitos Trabalhistas - Resumo Simplificado")

    st.markdown("""
    ### Principais Direitos:
    - **FGTS**: depósito de 8% do salário todos os meses.  
    - **INSS**: contribuição descontada para aposentadoria e benefícios.  
    - **13° salário**: pago no fim do ano ou dividido em duas parcelas.  
    - **Férias + 1/3 constitucional**: direito após 12 meses trabalhados.  
    - **Adicionais**: Noturno, Periculosidade, Insalubridade.  
    - **Vale Transporte / Vale Refeição**.  
    - **Horas Extras / Banco de Horas**.  
    - **Aviso Prévio / Rescisão**.
    """)

# --------------------------------------------------------------
#   RESUMO PREVIDÊNCIA
# --------------------------------------------------------------

elif menu == "Resumo Previdência":
    st.title("📚 Previdência Social - Explicação Rápida")

    st.markdown("""
    ### Previdência Social (INSS)  
    - Sistema de proteção do trabalhador.  
    - Garante: aposentadoria, auxílio-doença, salário-maternidade, pensão por morte, entre outros.  
    - Financiado pelas contribuições pagas por trabalhadores e empresas.

    ### História do INSS  
    - Criado em 1990 pela unificação de outros institutos previdenciários.  
    - Evoluiu com diversas reformas para equilibrar contas públicas.

    ### Tipos de Aposentadoria:
    - Idade  
    - Tempo de contribuição (nova regra por pontos)  
    - Aposentadoria especial  
    """)

# --------------------------------------------------------------
#   SOBRE O SISTEMA
# --------------------------------------------------------------

elif menu == "Sobre o Sistema":
    st.title("ℹ️ Sobre este Sistema")
    st.write("Sistema profissional de folha de pagamento + DRE com resumo jurídico, cálculos automáticos e exportação.")
