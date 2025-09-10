import streamlit as st
import pikepdf
import pdfplumber
import re
import os

st.set_page_config(page_title="Leitor de Boleto PDF", page_icon="💳", layout="centered")
st.title("💳 Extrair Linha Digitável do Boleto (PDF com ou sem senha)")

arquivo_pdf = st.file_uploader("Selecione o arquivo PDF", type=["pdf"])
senha = st.text_input("Digite a senha do PDF (opcional)", type="password",
                      placeholder="Se deixar em branco, vou tentar '1' automaticamente se o PDF pedir senha.")

def limpar(*paths):
    for p in paths:
        try:
            if p and os.path.exists(p): os.remove(p)
        except Exception:
            pass

def extrair_linha_digitavel(texto: str):
    # Normalizações para lidar com quebras e espaços estranhos
    t = texto.replace("\u00a0", " ").replace("\n", " ")
    t = re.sub(r"\s+", " ", t).strip()

    padroes = [
        # Formato com pontos em todos os blocos e separadores como ' ' OU '.'
        r"(?:\d{3}-\d[ .]*)?(\d{5}\.\d{5}[ .]\d{5}\.\d{6}[ .]\d{5}\.\d{6}[ .]\d[ .]\d{14})",
        # Formato clássico (com espaços entre blocos)
        r"(?:\d{3}-\d[ .]*)?(\d{5}\.\d{5}\s\d{5}\.\d{6}\s\d{5}\.\d{6}\s\d\s\d{14})",
    ]

    for pat in padroes:
        m = re.search(pat, t)
        if m:
            linha_formatada = m.group(1)
            linha_numeros = re.sub(r"\D", "", linha_formatada)
            return linha_formatada, linha_numeros

    # Fallback: procure uma sequência "estilo linha digitável" juntando os blocos pontilhados
    # 1) cole linhas que tenham padrão 5.5 ao menos duas vezes (indício forte de boleto)
    candidatos = re.findall(r"(?:\d{5}\.\d{5}.*?){2,}?\d", t)
    for c in candidatos:
        # extraia só dígitos e teste 47/48
        d = re.sub(r"\D", "", c)
        if len(d) in (47, 48):
            # tente reformatar no padrão "xxxxx.xxxxx xxxxx.xxxxxx xxxxx.xxxxxx d xxxxxxxxxxxxxx"
            # Isso é só para exibição; os dígitos já servem para pagamento/validação
            if len(d) == 47:
                blocos = [
                    f"{d[0:5]}.{d[5:10]}",
                    f"{d[10:15]}.{d[15:21]}",
                    f"{d[21:26]}.{d[26:32]}",
                    d[32],  # DV geral
                    d[33:47]
                ]
                return " ".join(blocos), d
            else:
                # arrecadação (48 dígitos) – deixe só os números
                return d, d

    return None, None

if arquivo_pdf:
    entrada = "entrada.pdf"
    saida = "boleto_sem_senha.pdf"
    try:
        with open(entrada, "wb") as f:
            f.write(arquivo_pdf.read())

        abriu = False
        try:
            with pikepdf.open(entrada) as pdf_aberto:
                pdf_aberto.save(saida)
                abriu = True
                st.info("🔓 PDF não exigiu senha. Processando normalmente.")
        except pikepdf.PasswordError:
            tentativa = senha if senha else "1"
            try:
                with pikepdf.open(entrada, password=tentativa) as pdf_protegido:
                    pdf_protegido.save(saida)
                    abriu = True
                    st.info("🔑 PDF desbloqueado.")
            except pikepdf.PasswordError:
                st.error("❌ Senha incorreta (nem a informada, nem '1' funcionaram).")
                limpar(entrada)
                st.stop()

        if not abriu:
            st.error("❌ Não foi possível abrir o PDF.")
            limpar(entrada, saida)
            st.stop()

        # Leitura e extração
        texto = ""
        with pdfplumber.open(saida) as pdf:
            for pagina in pdf.pages:
                conteudo = pagina.extract_text() or ""
                texto += conteudo + "\n"

        linha_formatada, linha_numeros = extrair_linha_digitavel(texto)

        if linha_numeros:
            st.success("✅ Linha digitável encontrada!")
            st.write("**Formatada:**")
            st.code(linha_formatada)
            st.write("**Somente números:**")
            st.code(linha_numeros)
        else:
            st.error("❌ Linha digitável não encontrada no PDF. Tente fazer upload do arquivo novamente ou envie uma imagem nítida do boleto.")

    except Exception as e:
        st.error(f"Erro ao processar PDF: {e}")
    finally:
        limpar(entrada, saida)
