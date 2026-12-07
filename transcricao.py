"""Transcrição de reuniões, assembleias e palestras com identificação de palestrantes.

Fluxo:
1. O áudio é transcrito pela AssemblyAI, separando o que cada palestrante disse.
2. O texto é dividido em blocos e revisado pelo Gemini (Google), que corrige
   gramática e organiza o conteúdo em ata, palestra ou letra de música.
3. O resultado é salvo em um arquivo .txt.

Uso:
    python transcricao.py reuniao.mp3
    python transcricao.py reuniao.mp3 -o ata.txt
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


def transcrever(caminho_audio):
    """Transcreve o áudio em português, com uma linha por fala de cada palestrante."""
    config = aai.TranscriptionConfig(speaker_labels=True, language_code="pt")
    transcricao = aai.Transcriber().transcribe(str(caminho_audio), config=config)
    if transcricao.status == aai.TranscriptStatus.error:
        raise RuntimeError(f"A AssemblyAI não conseguiu transcrever: {transcricao.error}")
    return "\n".join(f"Palestrante {fala.speaker}: {fala.text}" for fala in transcricao.utterances or [])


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


def processar(caminho_audio, chave_google, ao_progredir=None):
    """Transcreve o áudio e revisa o texto. Retorna o texto final.

    `ao_progredir(etapa, fracao)` é chamado a cada passo, para mostrar o progresso
    (fração de 0 a 1).
    """
    avisar = ao_progredir or (lambda etapa, fracao: None)

    avisar("Transcrevendo o áudio e identificando os palestrantes...", 0.05)
    texto = transcrever(caminho_audio)
    if not texto.strip():
        raise RuntimeError("Nenhuma fala foi encontrada no áudio.")

    blocos = dividir_em_blocos(texto)
    revisados = []
    for i, bloco in enumerate(blocos, start=1):
        avisar(f"Revisando o texto (parte {i} de {len(blocos)})...", 0.4 + 0.6 * (i - 1) / len(blocos))
        revisados.append(revisar_bloco(bloco, chave_google))

    avisar("Pronto!", 1.0)
    return "\n\n".join(revisados)


def main():
    parser = argparse.ArgumentParser(description="Transcreve e organiza áudios de reuniões e palestras.")
    parser.add_argument("audio", type=Path, help="arquivo de áudio (mp3, wav, m4a...)")
    parser.add_argument("-o", "--saida", type=Path,
                        help="arquivo .txt de saída (padrão: <audio>_transcricao.txt)")
    args = parser.parse_args()

    if not args.audio.is_file():
        sys.exit(f"Arquivo de áudio não encontrado: {args.audio}")
    saida = args.saida or args.audio.with_name(f"{args.audio.stem}_transcricao.txt")

    chave_google, chave_assemblyai = carregar_chaves()
    aai.settings.api_key = chave_assemblyai

    texto_final = processar(args.audio, chave_google, ao_progredir=lambda etapa, fracao: print(etapa))
    saida.write_text(texto_final, encoding="utf-8")
    print(f"\nPronto! Arquivo salvo em: {saida}")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, KeyboardInterrupt) as erro:
        sys.exit(f"\nERRO: {erro}")
