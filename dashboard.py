"""Painel web da transcrição.

1. Envie o áudio.
2. Clique em Transcrever.
3. Veja e baixe a transcrição fiel e a resposta organizada.

Para abrir, qualquer um destes:
- botão ▶️ do VS Code com este arquivo aberto, ou `python dashboard.py`
- Ctrl+Shift+B no VS Code, ou dois cliques em "Abrir Dashboard.bat" (Windows)
- streamlit run dashboard.py
"""

import io
import os
import subprocess
import sys
import tempfile
import threading
import webbrowser
import zipfile
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent


def _rodando_dentro_do_streamlit():
    try:
        from streamlit.runtime import exists
    except ImportError:
        return False
    return exists()


def _abrir_pelo_python():
    """Permite abrir o painel com `python dashboard.py` ou pelo botão ▶️ do VS Code.

    Instala as dependências que faltarem no Python em uso e inicia o Streamlit.
    """
    try:
        import assemblyai, dotenv, requests, streamlit  # noqa: F401
    except ImportError:
        print("Instalando as dependências (só na primeira vez, pode levar alguns minutos)...\n")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(PASTA / "requirements.txt")])

    print("\nAbrindo o painel em http://localhost:8501  (para fechar: Ctrl+C aqui no terminal)\n")
    threading.Timer(4, webbrowser.open, args=["http://localhost:8501"]).start()
    comando = [sys.executable, "-m", "streamlit", "run", str(Path(__file__).resolve()),
               "--server.headless", "true", "--browser.gatherUsageStats", "false"]
    try:
        sys.exit(subprocess.call(comando, cwd=PASTA))
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__" and not _rodando_dentro_do_streamlit():
    _abrir_pelo_python()

import assemblyai as aai  # noqa: E402
import streamlit as st  # noqa: E402

sys.path.insert(0, str(PASTA))

import transcricao  # noqa: E402

FORMATOS_ACEITOS = ["mp3", "wav", "m4a", "ogg", "flac", "aac", "mp4", "webm", "opus"]

st.set_page_config(page_title="Transcrição de Reuniões", page_icon="🎙️", layout="wide")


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
        st.caption("O áudio é enviado à AssemblyAI e o texto ao Google Gemini.")
    return google, assemblyai


def pacote_zip(nome, resultado):
    """Junta os arquivos de resultado em um .zip para baixar tudo de uma vez."""
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED) as zipado:
        zipado.writestr(f"{nome}_transcricao.txt", resultado["transcricao"])
        if resultado["resposta"]:
            zipado.writestr(f"{nome}_resposta.txt", resultado["resposta"])
    return memoria.getvalue()


def area_envio(chave_google, chave_assemblyai):
    """Coluna da esquerda: inserir o áudio, opções e botão de transcrever."""
    st.subheader("📤 Inserir áudio")
    arquivo = st.file_uploader("Arraste o arquivo aqui ou clique para escolher", type=FORMATOS_ACEITOS)
    if arquivo:
        st.audio(arquivo)

    with st.expander("Opções para mais precisão", expanded=False):
        palestrantes = st.number_input(
            "Quantas pessoas falam no áudio? (0 = detectar sozinho)", min_value=0, max_value=20, value=0,
            help="Informar o número certo deixa a separação entre palestrantes mais precisa.",
        )
        organizar = st.checkbox(
            "Gerar também a resposta organizada (ata, tópicos, decisões)", value=True,
            help="Desmarque para receber só a transcrição fiel, palavra por palavra.",
        )

    faltando = []
    if not arquivo:
        faltando.append("escolha um áudio")
    if not chave_assemblyai or (organizar and not chave_google):
        faltando.append("configure as chaves na barra lateral")

    clicou = st.button("🎙️ Transcrever", type="primary", use_container_width=True, disabled=bool(faltando))
    if faltando:
        st.caption("Para liberar o botão: " + " e ".join(faltando) + ".")

    if clicou:
        aai.settings.api_key = chave_assemblyai
        barra = st.progress(0.0, text="Enviando o áudio...")
        with tempfile.NamedTemporaryFile(suffix=Path(arquivo.name).suffix, delete=False) as temp:
            temp.write(arquivo.getbuffer())
            caminho_temp = temp.name
        try:
            resultado = transcricao.processar(
                caminho_temp, chave_google,
                ao_progredir=lambda etapa, fracao: barra.progress(min(fracao, 1.0), text=etapa),
                palestrantes=palestrantes or None,
                organizar=organizar,
            )
            st.session_state["resultado"] = resultado
            st.session_state["nome"] = Path(arquivo.name).stem
            st.session_state["quando"] = datetime.now().strftime("%d/%m/%Y %H:%M")
        except Exception as erro:  # mostra qualquer falha na tela em vez de derrubar o painel
            barra.empty()
            st.error(f"Não foi possível transcrever: {erro}")
        finally:
            os.remove(caminho_temp)


def area_resultado():
    """Coluna da direita: ver o resultado e baixar os arquivos."""
    st.subheader("📥 Resultado e downloads")
    resultado = st.session_state.get("resultado")
    if not resultado:
        st.info("O resultado aparece aqui depois que você clicar em **Transcrever**.")
        return

    nome = st.session_state["nome"]
    st.caption(f"Áudio: **{nome}** · transcrito em {st.session_state['quando']}")

    st.download_button("⬇️ Baixar tudo (.zip)", pacote_zip(nome, resultado),
                       file_name=f"{nome}_resultado.zip", mime="application/zip",
                       type="primary", use_container_width=True)

    abas = ["📝 Resposta organizada", "🗣️ Transcrição fiel"] if resultado["resposta"] else ["🗣️ Transcrição fiel"]
    for aba, titulo in zip(st.tabs(abas), abas):
        with aba:
            if titulo.endswith("organizada"):
                texto, sufixo = resultado["resposta"], "resposta"
                st.download_button("⬇️ Baixar resposta (.txt)", texto, file_name=f"{nome}_resposta.txt",
                                   mime="text/plain", use_container_width=True)
                st.markdown(texto)
            else:
                texto, sufixo = resultado["transcricao"], "transcricao"
                st.download_button("⬇️ Baixar transcrição (.txt)", texto, file_name=f"{nome}_transcricao.txt",
                                   mime="text/plain", use_container_width=True)
                st.text_area("Palavra por palavra, com o horário de cada fala", texto, height=450,
                             key=f"area_{sufixo}")

    if st.button("🔄 Limpar e transcrever outro áudio", use_container_width=True):
        st.session_state.pop("resultado", None)
        st.rerun()


def main():
    st.title("🎙️ Transcrição de Reuniões")
    st.write("Envie o áudio de uma reunião, assembleia ou palestra e receba a **transcrição fiel** "
             "(quem falou o quê, com horário) e uma **resposta organizada** em ata e tópicos.")

    chave_google, chave_assemblyai = chaves_configuradas()
    esquerda, direita = st.columns([2, 3], gap="large")
    with esquerda:
        area_envio(chave_google, chave_assemblyai)
    with direita:
        area_resultado()


main()
