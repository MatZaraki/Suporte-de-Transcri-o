import sys
import types
from unittest import mock

import pytest

# Permite rodar os testes sem a biblioteca da AssemblyAI instalada
sys.modules.setdefault("assemblyai", types.ModuleType("assemblyai"))

import transcricao  # noqa: E402


def test_dividir_em_blocos_respeita_tamanho():
    texto = "\n".join(["x" * 40] * 10)
    blocos = transcricao.dividir_em_blocos(texto, tamanho_maximo=100)
    assert all(len(b) <= 100 for b in blocos)
    assert "".join(blocos).replace("\n", "") == texto.replace("\n", "")


def test_dividir_em_blocos_texto_curto():
    assert transcricao.dividir_em_blocos("oi\ntudo bem") == ["oi\ntudo bem\n"]


def test_revisar_bloco_devolve_texto():
    resposta = mock.Mock()
    resposta.json.return_value = {"candidates": [{"content": {"parts": [{"text": "revisado"}]}}]}
    with mock.patch.object(transcricao.requests, "post", return_value=resposta) as post:
        assert transcricao.revisar_bloco("bloco", "chave") == "revisado"
    assert post.call_args.kwargs["headers"]["x-goog-api-key"] == "chave"


def test_revisar_bloco_tenta_de_novo_e_falha(monkeypatch):
    monkeypatch.setattr(transcricao.time, "sleep", lambda s: None)
    erro = transcricao.requests.ConnectionError("sem rede")
    with mock.patch.object(transcricao.requests, "post", side_effect=erro) as post:
        with pytest.raises(RuntimeError):
            transcricao.revisar_bloco("bloco", "chave")
    assert post.call_count == transcricao.TENTATIVAS


def test_carregar_chaves_exige_variaveis(monkeypatch):
    monkeypatch.setattr(transcricao, "load_dotenv", None)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("ASSEMBLYAI_API_KEY", raising=False)
    with pytest.raises(SystemExit):
        transcricao.carregar_chaves()


FALAS = [
    {"palestrante": "A", "inicio_ms": 0, "texto": "Bom dia a todos."},
    {"palestrante": "B", "inicio_ms": 3_725_400, "texto": "Bom dia."},
]


def test_formatar_tempo():
    assert transcricao.formatar_tempo(0) == "00:00:00"
    assert transcricao.formatar_tempo(3_725_400) == "01:02:05"


def test_formatar_falas_com_e_sem_tempo():
    assert transcricao.formatar_falas(FALAS).splitlines() == [
        "[00:00:00] Palestrante A: Bom dia a todos.",
        "[01:02:05] Palestrante B: Bom dia.",
    ]
    assert transcricao.formatar_falas(FALAS, com_tempo=False).startswith("Palestrante A:")


def test_processar_devolve_transcricao_e_resposta(monkeypatch):
    monkeypatch.setattr(transcricao, "transcrever", lambda caminho, palestrantes=None: FALAS)
    enviados = []
    monkeypatch.setattr(transcricao, "revisar_bloco", lambda bloco, chave: enviados.append(bloco) or "Ata")
    etapas = []
    resultado = transcricao.processar("a.mp3", "chave", ao_progredir=lambda e, f: etapas.append(f))
    assert resultado["resposta"] == "Ata"
    assert "[01:02:05] Palestrante B: Bom dia." in resultado["transcricao"]
    assert "[" not in enviados[0]  # o Gemini recebe o texto sem horários
    assert etapas[0] < etapas[-1] == 1.0


def test_processar_so_transcricao_nao_chama_gemini(monkeypatch):
    monkeypatch.setattr(transcricao, "transcrever", lambda caminho, palestrantes=None: FALAS)
    monkeypatch.setattr(transcricao, "revisar_bloco", lambda *a: pytest.fail("não devia revisar"))
    resultado = transcricao.processar("a.mp3", organizar=False)
    assert resultado["resposta"] is None and "Palestrante A" in resultado["transcricao"]


def test_processar_sem_falas(monkeypatch):
    monkeypatch.setattr(transcricao, "transcrever", lambda caminho, palestrantes=None: [])
    with pytest.raises(RuntimeError):
        transcricao.processar("a.mp3", "chave")


def test_transcrever_usa_numero_de_palestrantes(monkeypatch):
    capturado = {}

    class Config:
        def __init__(self, **opcoes):
            capturado.update(opcoes)

    fala = type("Fala", (), {"speaker": "A", "start": 1500, "text": "Oi"})()
    resultado = type("R", (), {"status": "ok", "utterances": [fala]})()
    transcritor = type("T", (), {"transcribe": lambda self, caminho, config: resultado})
    aai = transcricao.aai
    monkeypatch.setattr(aai, "TranscriptionConfig", Config, raising=False)
    monkeypatch.setattr(aai, "Transcriber", transcritor, raising=False)
    monkeypatch.setattr(aai, "TranscriptStatus", type("S", (), {"error": "error"}), raising=False)
    falas = transcricao.transcrever("a.mp3", palestrantes=3)
    assert capturado["speakers_expected"] == 3 and capturado["language_code"] == "pt"
    assert falas == [{"palestrante": "A", "inicio_ms": 1500, "texto": "Oi"}]
