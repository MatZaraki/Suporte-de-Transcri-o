import os
import sys

import assemblyai as aai
import requests

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# CONFIGURAÇÕES
# As chaves NUNCA ficam no código: vêm de variáveis de ambiente ou do arquivo .env
# (veja .env.example). O .env está no .gitignore e não vai para o GitHub.
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")
ASSEMBLYAI_API_KEY = os.environ.get("ASSEMBLYAI_API_KEY")

if not GOOGLE_API_KEY or not ASSEMBLYAI_API_KEY:
    sys.exit("Defina GOOGLE_API_KEY e ASSEMBLYAI_API_KEY no arquivo .env (veja .env.example).")

aai.settings.api_key = ASSEMBLYAI_API_KEY

if len(sys.argv) < 2:
    sys.exit("Uso: python transcricao.py <arquivo_de_audio> [arquivo_de_saida.txt]")

caminho_audio = sys.argv[1]
caminho_saida = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(caminho_audio)[0] + "_transcricao.txt"

def dividir_em_blocos(texto, caracteres_max=12000):
    paragrafos = texto.split('\n')
    blocos = []
    bloco_atual = ""
    for p in paragrafos:
        if len(bloco_atual) + len(p) < caracteres_max:
            bloco_atual += p + "\n"
        else:
            blocos.append(bloco_atual)
            bloco_atual = p + "\n"
    blocos.append(bloco_atual)
    return blocos

print("Iniciando processamento com Identificação Automática...")

try:
    transcritor = aai.Transcriber()
    config = aai.TranscriptionConfig(speaker_labels=True, language_code="pt")
    
    print("Transcrevendo...")
    transcricao = transcritor.transcribe(caminho_audio, config=config)
    texto_completo = "\n".join([f"Palestrante {f.speaker}: {f.text}" for f in transcricao.utterances])

    blocos = dividir_em_blocos(texto_completo)
    
    texto_final_revisado = ""
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent"
    headers = {"x-goog-api-key": GOOGLE_API_KEY, "Content-Type": "application/json"}

    for i, bloco in enumerate(blocos):
        print(f"-> Processando bloco {i+1}/{len(blocos)}...")
        
        # --- PROMPT INTELIGENTE ---
        comando = (
            "Analise o texto a seguir. "
            "1. IDENTIFICAÇÃO: É uma música, uma reunião de trabalho, uma palestra ou uma conversa informal? "
            "2. FORMATAÇÃO: "
            "   - Se for MÚSICA: Ignore os 'Palestrantes', remova tags de tempo, e estruture como letra (Versos, Refrão, Ponte). "
            "   - Se for REUNIÃO/CONVERSA: Mantenha os palestrantes, estruture como ata com tópicos e decisões. "
            "   - Se for PALESTRA: Formate com introdução, tópicos de desenvolvimento e conclusão. "
            "3. REGRA GERAL: Não resuma o conteúdo, mantenha as informações originais, corrija apenas gramática e ortografia. "
            "Texto:\n\n" + bloco
        )
        
        payload = {"contents": [{"parts": [{"text": comando}]}]}
        response = requests.post(url, json=payload, headers=headers)
        
        if response.status_code == 200:
            texto_final_revisado += response.json()['candidates'][0]['content']['parts'][0]['text'] + "\n\n"
        else:
            print(f"Erro no bloco {i+1}: {response.text}")

    with open(caminho_saida, "w", encoding="utf-8") as f:
        f.write(texto_final_revisado)
        
    print(f"\nSucesso! Arquivo final salvo em: {caminho_saida}")

except Exception as e:
    print(f"\nERRO: {e}")
