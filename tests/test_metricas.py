import pandas as pd
import pytest

from src.avaliador_llm import avaliar_perguntas
from src.gerar_dados import gerar_base
from src.metricas import (
    perguntas_sem_resposta,
    resumo_por_periodo,
    taxa_fallback,
    taxa_resolucao,
    taxa_transferencia,
)


def _mini_base() -> pd.DataFrame:
    """Duas conversas: c1 resolvida; c2 com dois fallbacks e transferida."""
    fb = "Desculpe, não entendi. Pode reformular sua pergunta?"
    linhas = [
        ("c1", 1, "usuario", "Como faço minha matrícula?", False),
        ("c1", 1, "bot", "[resposta sobre matricula]", False),
        ("c2", 1, "usuario", "Tem bolsa?", True),
        ("c2", 1, "bot", fb, True),
        ("c2", 2, "usuario", "Tem bolsa?", True),
        ("c2", 2, "bot", fb, True),
    ]
    df = pd.DataFrame(linhas, columns=["conversa_id", "turno", "remetente", "mensagem", "transferido"])
    df["data"] = "2026-10-01"
    df["periodo"] = "antes"
    return df


def test_taxa_fallback():
    assert taxa_fallback(_mini_base()) == pytest.approx(2 / 3)


def test_taxa_transferencia():
    assert taxa_transferencia(_mini_base()) == pytest.approx(0.5)


def test_taxa_resolucao():
    assert taxa_resolucao(_mini_base()) == pytest.approx(0.5)


def test_perguntas_sem_resposta():
    top = perguntas_sem_resposta(_mini_base())
    assert top.iloc[0]["mensagem"] == "Tem bolsa?"
    assert top.iloc[0]["ocorrencias"] == 2


def test_curadoria_reduz_fallback_na_base_ficticia():
    resumo = resumo_por_periodo(gerar_base()).set_index("periodo")
    assert resumo.loc["depois", "fallback_%"] < resumo.loc["antes", "fallback_%"]


def test_avaliador_sem_chave(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    resultado = avaliar_perguntas(["Como cadastro meu estágio obrigatório?"])
    assert resultado.iloc[0]["tema"] == "estagio"
    assert resultado.iloc[0]["origem"] == "regra"
