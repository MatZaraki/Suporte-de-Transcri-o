"""Transcrição de reuniões, assembleias e palestras com identificação de palestrantes.

Fluxo:
1. O áudio é transcrito pela AssemblyAI, separando o que cada palestrante disse.
2. O texto é dividido em blocos e revisado pelo Gemini (Google), que corrige
   gramática e organiza o conteúdo em ata, palestra ou letra de música.
3. O resultado é salvo em um arquivo .txt.

Uso:
    python transcricao.py reuniao.mp3
    python transcricao.py reuniao.mp3 --palestrantes 3
    python transcricao.py reuniao.mp3 --so-transcricao
"""

import argparse
import os
import sys
import time
from pathlib import Path

import assemblyai as aai
import requests

try:
    from dotenv import load_dotenv
except ImportError:  # python-dotenv é opcional: as variáveis podem vir do sistema
    load_dotenv = None

GEMINI_MODELO = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODELO}:generateContent"
TAMANHO_MAXIMO_BLOCO = 12_000  # caracteres enviados ao Gemini por vez
TENTATIVAS = 3
TIMEOUT_SEGUNDOS = 120

PROMPT_REVISAO = (
    "Analise o texto a seguir.\n"
    "1. IDENTIFICAÇÃO: é uma música, uma reunião de trabalho, uma palestra ou uma conversa informal?\n"
    "2. FORMATAÇÃO:\n"
    "   - Se for MÚSICA: ignore os 'Palestrantes', remova marcações de tempo e estruture como letra "
    "(versos, refrão, ponte).\n"
    "   - Se for REUNIÃO/CONVERSA: mantenha os palestrantes e estruture como ata, com tópicos e decisões.\n"
    "   - Se for PALESTRA: formate com introdução, tópicos de desenvolvimento e conclusão.\n"
    "3. REGRA GERAL: não resuma o conteúdo, mantenha as informações originais e corrija apenas "
    "gramática e ortografia.\n\n"
    "Texto:\n\n"
)


def carregar_chaves():
    """Lê as chaves de API do ambiente (ou do arquivo .env). Encerra se faltar alguma."""
    if load_dotenv:
        load_dotenv()
    google = os.environ.get("GOOGLE_API_KEY")
    assemblyai = os.environ.get("ASSEMBLYAI_API_KEY")
    faltando = [nome for nome, valor in
                (("GOOGLE_API_KEY", google), ("ASSEMBLYAI_API_KEY", assemblyai)) if not valor]
    if faltando:
        sys.exit(f"Faltam as variáveis {', '.join(faltando)}. Crie o arquivo .env a partir do .env.example.")
    return google, assemblyai


def dividir_em_blocos(texto, tamanho_maximo=TAMANHO_MAXIMO_BLOCO):
    """Divide o texto em blocos de até `tamanho_maximo` caracteres, sem cortar parágrafos."""
    blocos, atual = [], ""
    for paragrafo in texto.split("\n"):
        if atual and len(atual) + len(paragrafo) >= tamanho_maximo:
            blocos.append(atual)
            atual = ""
        atual += paragrafo + "\n"
    if atual.strip():
        blocos.append(atual)
    return blocos


def transcrever(caminho_audio, palestrantes=None):
    """Transcreve o áudio em português e devolve a lista de falas.

    Cada fala é um dicionário {"palestrante", "inicio_ms", "texto"}.
    `palestrantes`: quantas pessoas falam no áudio, se você souber. Informar
    esse número deixa a separação entre palestrantes mais precisa.
    """
    opcoes = {"speaker_labels": True, "language_code": "pt", "punctuate": True, "format_text": True}
    if palestrantes:
        opcoes["speakers_expected"] = int(palestrantes)
    config = aai.TranscriptionConfig(**opcoes)
    resultado = aai.Transcriber().transcribe(str(caminho_audio), config=config)
    if resultado.status == aai.TranscriptStatus.error:
        raise RuntimeError(f"A AssemblyAI não conseguiu transcrever: {resultado.error}")
    return [
        {"palestrante": fala.speaker, "inicio_ms": fala.start, "texto": fala.text}
        for fala in resultado.utterances or []
    ]


def formatar_tempo(ms):
    """Converte milissegundos em HH:MM:SS."""
    segundos = int(ms // 1000)
    return f"{segundos // 3600:02d}:{segundos % 3600 // 60:02d}:{segundos % 60:02d}"


def formatar_falas(falas, com_tempo=True):
    """Monta o texto da transcrição, uma fala por linha."""
    linhas = []
    for fala in falas:
        prefixo = f"[{formatar_tempo(fala['inicio_ms'])}] " if com_tempo else ""
        linhas.append(f"{prefixo}Palestrante {fala['palestrante']}: {fala['texto']}")
    return "\n".join(linhas)


def revisar_bloco(bloco, chave_google):
    """Envia um bloco ao Gemini e devolve o texto revisado. Tenta de novo em caso de falha."""
    payload = {"contents": [{"parts": [{"text": PROMPT_REVISAO + bloco}]}]}
    headers = {"x-goog-api-key": chave_google, "Content-Type": "application/json"}

    for tentativa in range(1, TENTATIVAS + 1):
        try:
            resposta = requests.post(GEMINI_URL, json=payload, headers=headers, timeout=TIMEOUT_SEGUNDOS)
            resposta.raise_for_status()
            return resposta.json()["candidates"][0]["content"]["parts"][0]["text"]
        except (requests.RequestException, KeyError, IndexError) as erro:
            if tentativa == TENTATIVAS:
                raise RuntimeError(f"Falha ao revisar bloco após {TENTATIVAS} tentativas: {erro}") from erro
            time.sleep(2 ** tentativa)


def processar(caminho_audio, chave_google=None, ao_progredir=None, palestrantes=None, organizar=True):
    """Transcreve o áudio e, se `organizar` for True, gera a resposta organizada.

    Retorna {"transcricao": texto fiel com horários, "resposta": texto organizado ou None}.
    `ao_progredir(etapa, fracao)` é chamado a cada passo (fração de 0 a 1).
    """
    avisar = ao_progredir or (lambda etapa, fracao: None)

    avisar("Transcrevendo o áudio e identificando os palestrantes...", 0.05)
    falas = transcrever(caminho_audio, palestrantes)
    if not falas:
        raise RuntimeError("Nenhuma fala foi encontrada no áudio.")
    resultado = {"transcricao": formatar_falas(falas, com_tempo=True), "resposta": None}

    if organizar:
        if not chave_google:
            raise RuntimeError("Falta a chave do Google para gerar a resposta organizada.")
        blocos = dividir_em_blocos(formatar_falas(falas, com_tempo=False))
        revisados = []
        for i, bloco in enumerate(blocos, start=1):
            avisar(f"Organizando a resposta (parte {i} de {len(blocos)})...",
                   0.4 + 0.6 * (i - 1) / len(blocos))
            revisados.append(revisar_bloco(bloco, chave_google))
        resultado["resposta"] = "\n\n".join(revisados)

    avisar("Pronto!", 1.0)
    return resultado


def main():
    parser = argparse.ArgumentParser(description="Transcreve e organiza áudios de reuniões e palestras.")
    parser.add_argument("audio", type=Path, help="arquivo de áudio (mp3, wav, m4a...)")
    parser.add_argument("-p", "--palestrantes", type=int,
                        help="quantas pessoas falam no áudio (deixa a separação mais precisa)")
    parser.add_argument("--so-transcricao", action="store_true",
                        help="gera só a transcrição fiel, sem a resposta organizada")
    args = parser.parse_args()

    if not args.audio.is_file():
        sys.exit(f"Arquivo de áudio não encontrado: {args.audio}")

    chave_google, chave_assemblyai = carregar_chaves()
    aai.settings.api_key = chave_assemblyai

    resultado = processar(args.audio, chave_google, ao_progredir=lambda etapa, fracao: print(etapa),
                          palestrantes=args.palestrantes, organizar=not args.so_transcricao)

    arquivo_transcricao = args.audio.with_name(f"{args.audio.stem}_transcricao.txt")
    arquivo_transcricao.write_text(resultado["transcricao"], encoding="utf-8")
    print(f"\nTranscrição fiel salva em: {arquivo_transcricao}")
    if resultado["resposta"]:
        arquivo_resposta = args.audio.with_name(f"{args.audio.stem}_resposta.txt")
        arquivo_resposta.write_text(resultado["resposta"], encoding="utf-8")
        print(f"Resposta organizada salva em: {arquivo_resposta}")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, KeyboardInterrupt) as erro:
        sys.exit(f"\nERRO: {erro}")
