# Suporte de Transcrição

Painel web e ferramenta de linha de comando que transformam o áudio de **reuniões, assembleias e palestras** em texto organizado, identificando quem falou o quê.

## Como funciona

1. **Transcrição:** a [AssemblyAI](https://www.assemblyai.com/) transcreve o áudio em português e separa as falas por palestrante.
2. **Revisão:** o texto é enviado em blocos ao **Gemini** (Google), que identifica o tipo de conteúdo e formata o resultado:
   - reunião ou conversa → ata com palestrantes, tópicos e decisões
   - palestra → introdução, desenvolvimento e conclusão
   - música → letra com versos e refrão
3. **Resultado:** um arquivo `.txt` pronto para usar. O texto não é resumido, só tem a gramática e a ortografia corrigidas.

## Requisitos

- Python 3.9 ou superior
- Chave de API da [AssemblyAI](https://www.assemblyai.com/dashboard)
- Chave de API do [Google AI Studio](https://aistudio.google.com/apikey)

## Instalação

```bash
git clone https://github.com/MatZaraki/Suporte-de-Transcri-o.git
cd Suporte-de-Transcri-o
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

Copie o arquivo `.env.example` para `.env` e coloque suas chaves:

```
GOOGLE_API_KEY=sua_chave_do_google
ASSEMBLYAI_API_KEY=sua_chave_da_assemblyai
```

> O `.env` está no `.gitignore`: suas chaves nunca vão para o GitHub.

## Uso

### Painel (mais fácil)

No Windows, abra o painel de um destes jeitos:

- **Pelo Explorador de Arquivos:** dê dois cliques em **`Abrir Dashboard.bat`**.
- **Pelo VS Code:** com esta pasta aberta, aperte **Ctrl+Shift+B**.

Na primeira vez ele cria um ambiente próprio (`.venv`) e instala o que falta; isso leva alguns minutos. Depois, o navegador abre sozinho. Para fechar o painel, feche a janela preta (ou o terminal do VS Code).

Em outros sistemas, rode:

```bash
streamlit run dashboard.py
```

O painel abre no navegador:

1. escolha o arquivo de áudio (mp3, wav, m4a, ogg, mp4…);
2. clique em **Transcrever** e acompanhe a barra de progresso;
3. veja o resultado na tela, copie ou baixe em `.txt` ou `.md`.

Se as chaves não estiverem no `.env`, o painel deixa digitá-las na barra lateral.

### Linha de comando

```bash
python transcricao.py reuniao.mp3              # salva em reuniao_transcricao.txt
python transcricao.py reuniao.mp3 -o ata.txt   # escolhe o arquivo de saída
```

## Testes

```bash
pip install -r requirements-dev.txt
pytest
```
