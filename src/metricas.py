"""Métricas de curadoria de chatbot.

Todas as funções recebem o DataFrame de mensagens (uma linha por mensagem) com as colunas:
conversa_id, data, periodo, remetente, mensagem, intencao_detectada, confianca, transferido.
"""
from __future__ import annotations

import pandas as pd

RESPOSTA_FALLBACK = "Desculpe, não entendi"


def marcar_fallback(df: pd.DataFrame) -> pd.DataFrame:
    """Adiciona a coluna booleana `fallback` às mensagens do bot."""
    out = df.copy()
    out["fallback"] = (out["remetente"] == "bot") & out["mensagem"].str.startswith(RESPOSTA_FALLBACK)
    return out


def taxa_fallback(df: pd.DataFrame) -> float:
    """Respostas 'não entendi' ÷ total de respostas do bot."""
    bot = marcar_fallback(df).query("remetente == 'bot'")
    return float(bot["fallback"].mean()) if len(bot) else 0.0


def taxa_transferencia(df: pd.DataFrame) -> float:
    """Conversas transferidas para humano ÷ total de conversas."""
    conversas = df.groupby("conversa_id")["transferido"].first()
    return float(conversas.mean()) if len(conversas) else 0.0


def taxa_resolucao(df: pd.DataFrame) -> float:
    """Conversas encerradas sem transferência e sem fallback na última resposta ÷ total de conversas."""
    bot = marcar_fallback(df).query("remetente == 'bot'")
    ultima = bot.sort_values("turno").groupby("conversa_id").last()
    resolvidas = (~ultima["transferido"]) & (~ultima["fallback"])
    return float(resolvidas.mean()) if len(resolvidas) else 0.0


def perguntas_sem_resposta(df: pd.DataFrame, top: int = 10) -> pd.DataFrame:
    """Perguntas do usuário que levaram a fallback, com contagem."""
    marcado = marcar_fallback(df)
    bot_fb = marcado.query("remetente == 'bot' and fallback")[["conversa_id", "turno"]]
    perguntas = marcado.query("remetente == 'usuario'").merge(bot_fb, on=["conversa_id", "turno"])
    return (
        perguntas.groupby("mensagem").size().sort_values(ascending=False).head(top)
        .rename("ocorrencias").reset_index()
    )


def fallback_por_semana(df: pd.DataFrame) -> pd.DataFrame:
    """Taxa de fallback por semana (segunda-feira como início)."""
    bot = marcar_fallback(df).query("remetente == 'bot'").copy()
    bot["semana"] = pd.to_datetime(bot["data"]).dt.to_period("W-SUN").dt.start_time
    return bot.groupby("semana")["fallback"].mean().rename("taxa_fallback").reset_index()


def resumo_por_periodo(df: pd.DataFrame) -> pd.DataFrame:
    """Tabela antes × depois com as principais métricas (em %)."""
    linhas = []
    for periodo, parte in df.groupby("periodo", sort=False):
        linhas.append(
            {
                "periodo": periodo,
                "conversas": parte["conversa_id"].nunique(),
                "fallback_%": round(100 * taxa_fallback(parte), 1),
                "transferencia_%": round(100 * taxa_transferencia(parte), 1),
                "resolucao_%": round(100 * taxa_resolucao(parte), 1),
            }
        )
    return pd.DataFrame(linhas)
