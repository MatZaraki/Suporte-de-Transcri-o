# Suporte de Transcrição

[![Testes](https://github.com/MatZaraki/suporte-de-transcricao/actions/workflows/testes.yml/badge.svg)](https://github.com/MatZaraki/suporte-de-transcricao/actions/workflows/testes.yml) ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![Streamlit](https://img.shields.io/badge/Streamlit-framework-555?logo=streamlit&logoColor=white) [![Licença: MIT](https://img.shields.io/badge/Licen%C3%A7a-MIT-green.svg)](LICENSE)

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
git clone https://github.com/MatZaraki/suporte-de-transcricao.git
cd suporte-de-transcricao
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
- **Pelo VS Code:** abra o `dashboard.py` e clique no botão ▶️ (ou aperte **Ctrl+Shift+B** com esta pasta aberta).

Na primeira vez ele cria um ambiente próprio (`.venv`) e instala o que falta; isso leva alguns minutos. Depois, o navegador abre sozinho. Para fechar o painel, feche a janela preta (ou o terminal do VS Code).

Em outros sistemas, rode:

```bash
streamlit run dashboard.py
```

O painel abre no navegador com duas áreas:

- **📤 Inserir áudio:** arraste o arquivo (mp3, wav, m4a, ogg, mp4…), ouça para conferir e clique em **Transcrever**. Em *Opções para mais precisão* dá para informar quantas pessoas falam, o que melhora a separação entre palestrantes.
- **📥 Resultado e downloads:** acompanhe a barra de progresso e receba:
  - **Transcrição fiel:** palavra por palavra, com quem falou e o horário de cada fala (`[00:12:34] Palestrante A: ...`);
  - **Resposta organizada:** ata, palestra ou letra formatada, com a gramática corrigida e sem resumir o conteúdo;
  - botões para baixar cada arquivo em `.txt`, ou **tudo de uma vez em `.zip`**.

Se as chaves não estiverem no `.env`, o painel deixa digitá-las na barra lateral.

### Linha de comando

```bash
python transcricao.py reuniao.mp3                    # transcrição fiel + resposta organizada
python transcricao.py reuniao.mp3 --palestrantes 3   # informa quantas pessoas falam
python transcricao.py reuniao.mp3 --so-transcricao   # só a transcrição fiel
```

Os arquivos são salvos ao lado do áudio: `reuniao_transcricao.txt` e `reuniao_resposta.txt`.

## Limites

- **Painel:** áudios de até 2 GB (ajustável em `.streamlit/config.toml`).
- **AssemblyAI:** até 2,2 GB por arquivo enviado e até 10 horas de áudio.
- **Custo:** cada transcrição consome créditos da AssemblyAI e do Google. Acompanhe pelos painéis das duas contas.

## Usar em outro computador

1. Instale o Python (python.org, marcando "Add python.exe to PATH").
2. Baixe este repositório (`git clone` ou "Code › Download ZIP" no GitHub).
3. Copie o seu arquivo `.env` para a pasta. Ele não vai para o GitHub, então precisa ser levado à parte (pen drive, e-mail para você mesmo…).
4. Dê dois cliques em `Abrir Dashboard.bat`. Na primeira vez ele instala tudo sozinho.

## Testes

```bash
pip install -r requirements-dev.txt
pytest
```

## Licença

Distribuído sob a licença MIT. Veja o arquivo [LICENSE](LICENSE).
