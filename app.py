"""Painel de curadoria do chatbot (Streamlit).

Uso:
    streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import streamlit as st

from src.avaliador_llm import avaliar_perguntas
from src.gerar_dados import gerar_base
from src.metricas import (
    fallback_por_semana,
    perguntas_sem_resposta,
    resumo_por_periodo,
    taxa_fallback,
    taxa_resolucao,
    taxa_transferencia,
)

st.set_page_config(page_title="Curadoria de Chatbot", layout="wide")
st.title("Curadoria de Chatbot — painel de métricas")
st.caption("Dados 100% fictícios de um chatbot de atendimento da 'Faculdade Horizonte'.")

CAMINHO = Path("data/conversas_ficticias.csv")


@st.cache_data
def carregar() -> pd.DataFrame:
    return pd.read_csv(CAMINHO) if CAMINHO.exists() else gerar_base()


df = carregar()
periodo = st.sidebar.radio("Período", ["todos", "antes", "depois"])
filtrado = df if periodo == "todos" else df[df["periodo"] == periodo]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Conversas", filtrado["conversa_id"].nunique())
c2.metric("Taxa de fallback", f"{100 * taxa_fallback(filtrado):.1f}%")
c3.metric("Taxa de transferência", f"{100 * taxa_transferencia(filtrado):.1f}%")
c4.metric("Taxa de resolução", f"{100 * taxa_resolucao(filtrado):.1f}%")

st.subheader("Antes × depois da curadoria")
st.dataframe(resumo_por_periodo(df), hide_index=True, width="stretch")

st.subheader("Taxa de fallback por semana")
semanal = fallback_por_semana(df).set_index("semana")
st.line_chart(semanal["taxa_fallback"] * 100, y_label="% de respostas 'não entendi'")

st.subheader("Perguntas mais frequentes sem resposta")
top = perguntas_sem_resposta(filtrado, top=10)
st.dataframe(top, hide_index=True, width="stretch")

if st.button("Gerar sugestões de curadoria com LLM"):
    with st.spinner("Avaliando perguntas..."):
        st.dataframe(avaliar_perguntas(top["mensagem"].tolist()), hide_index=True, width="stretch")
