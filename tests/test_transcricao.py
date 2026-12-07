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


def test_processar_avisa_progresso_e_junta_blocos(monkeypatch):
    monkeypatch.setattr(transcricao, "transcrever", lambda caminho: "Palestrante A: oi\nPalestrante B: olá")
    monkeypatch.setattr(transcricao, "revisar_bloco", lambda bloco, chave: "revisado")
    etapas = []
    texto = transcricao.processar("audio.mp3", "chave", ao_progredir=lambda e, f: etapas.append(f))
    assert texto == "revisado"
    assert etapas[0] < etapas[-1] == 1.0


def test_processar_sem_falas(monkeypatch):
    monkeypatch.setattr(transcricao, "transcrever", lambda caminho: "  ")
    with pytest.raises(RuntimeError):
        transcricao.processar("audio.mp3", "chave")
