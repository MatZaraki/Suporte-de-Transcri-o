"""Painel web da transcrição: envie o áudio, clique em Transcrever e baixe o resultado.

Para abrir:  streamlit run dashboard.py
(no Windows também dá para dar dois cliques em "Abrir Dashboard.bat")
"""

import os
import tempfile
from pathlib import Path

import assemblyai as aai
import streamlit as st

import transcricao

FORMATOS_ACEITOS = ["mp3", "wav", "m4a", "ogg", "flac", "aac", "mp4", "webm", "opus"]

st.set_page_config(page_title="Transcrição de Reuniões", page_icon="🎙️", layout="centered")


def chaves_configuradas():
    """Lê as chaves do .env. Se faltar alguma, permite digitar na barra lateral."""
    if transcricao.load_dotenv:
        transcricao.load_dotenv()
    google = os.environ.get("GOOGLE_API_KEY", "")
    assemblyai = os.environ.get("ASSEMBLYAI_API_KEY", "")
    if "COLE_AQUI" in assemblyai:
        assemblyai = ""

    with st.sidebar:
        st.header("⚙️ Configuração")
        if google and assemblyai:
            st.success("Chaves carregadas do arquivo .env")
        else:
            st.warning("Chaves não encontradas no .env. Digite abaixo (valem só enquanto o painel estiver aberto).")
            google = st.text_input("Chave do Google (Gemini)", value=google, type="password")
            assemblyai = st.text_input("Chave da AssemblyAI", value=assemblyai, type="password")
        st.caption("Os áudios vão para a AssemblyAI e o texto para o Google Gemini.")
    return google, assemblyai


def main():
    st.title("🎙️ Transcrição de Reuniões")
    st.write(
        "Envie o áudio de uma reunião, assembleia ou palestra. O sistema identifica quem falou, "
        "corrige o texto e organiza tudo em ata ou tópicos."
    )

    chave_google, chave_assemblyai = chaves_configuradas()

    arquivo = st.file_uploader("1. Escolha o arquivo de áudio", type=FORMATOS_ACEITOS)
    if arquivo:
        st.audio(arquivo)

    pode_transcrever = bool(arquivo and chave_google and chave_assemblyai)
    if st.button("2. Transcrever", type="primary", use_container_width=True, disabled=not pode_transcrever):
        aai.settings.api_key = chave_assemblyai
        barra = st.progress(0.0, text="Preparando...")
        sufixo = Path(arquivo.name).suffix
        with tempfile.NamedTemporaryFile(suffix=sufixo, delete=False) as temp:
            temp.write(arquivo.getbuffer())
            caminho_temp = temp.name
        try:
            texto = transcricao.processar(
                caminho_temp, chave_google,
                ao_progredir=lambda etapa, fracao: barra.progress(min(fracao, 1.0), text=etapa),
            )
            st.session_state["resultado"] = texto
            st.session_state["nome_audio"] = Path(arquivo.name).stem
        except Exception as erro:  # mostra qualquer falha na tela em vez de derrubar o painel
            barra.empty()
            st.error(f"Não foi possível transcrever: {erro}")
        finally:
            os.remove(caminho_temp)

    if not pode_transcrever and not st.session_state.get("resultado"):
        if not arquivo:
            st.info("Escolha um arquivo de áudio para começar.")
        else:
            st.info("Configure as chaves na barra lateral para liberar o botão.")

    texto = st.session_state.get("resultado")
    if texto:
        st.divider()
        st.subheader("3. Resultado")
        nome = st.session_state.get("nome_audio", "transcricao")
        col1, col2 = st.columns(2)
        col1.download_button("⬇️ Baixar .txt", texto, file_name=f"{nome}_transcricao.txt",
                             mime="text/plain", use_container_width=True)
        col2.download_button("⬇️ Baixar .md", texto, file_name=f"{nome}_transcricao.md",
                             mime="text/markdown", use_container_width=True)
        aba_formatada, aba_texto = st.tabs(["Visualizar", "Texto para copiar"])
        with aba_formatada:
            st.markdown(texto)
        with aba_texto:
            st.code(texto, language=None, wrap_lines=True)
        if st.button("Limpar e transcrever outro áudio"):
            st.session_state.pop("resultado", None)
            st.rerun()


main()
