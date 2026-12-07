# Suporte de Transcrição

Transcreve áudios de assembleias, reuniões e palestras com mais de uma pessoa, identificando cada palestrante (AssemblyAI) e revisando o texto final com o Gemini (Google).

## Como usar

1. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
2. Copie `.env.example` para `.env` e coloque suas chaves:
   ```
   GOOGLE_API_KEY=...
   ASSEMBLYAI_API_KEY=...
   ```
   O arquivo `.env` não é enviado ao GitHub.
3. Rode:
   ```bash
   python transcricao.py reuniao.mp3 ata.txt
   ```
   Se não informar o arquivo de saída, ele salva como `reuniao_transcricao.txt`.
