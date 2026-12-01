"""LLM como avaliador: classifica perguntas que caíram em fallback e sugere a curadoria.

Com OPENAI_API_KEY no .env, usa o modelo definido em OPENAI_MODEL (padrão: gpt-4o-mini).
Sem chave, usa uma classificação simples por palavras-chave, para o projeto rodar sem custo.

Uso:
    python -m src.avaliador_llm          # avalia as 10 perguntas mais frequentes sem resposta
"""
from __future__ import annotations

import json
import os
from typing import Literal

import pandas as pd
from pydantic import BaseModel, Field, ValidationError

PROMPT_SISTEMA = """Você é analista de curadoria de um chatbot de atendimento de uma faculdade.
Recebe uma pergunta de aluno que o chatbot NÃO entendeu.
Responda APENAS com um JSON válido, sem texto antes ou depois, neste formato:
{"tema": "<tema curto em minúsculas, ex.: estagio>",
 "intencao_sugerida": "<nome de intenção em snake_case>",
 "sentimento": "positivo" | "neutro" | "negativo",
 "sugestao_de_resposta": "<resposta curta e cordial que o bot poderia dar, sem inventar prazos ou valores>"}"""


class Avaliacao(BaseModel):
    tema: str
    intencao_sugerida: str
    sentimento: Literal["positivo", "neutro", "negativo"]
    sugestao_de_resposta: str = Field(max_length=400)


PALAVRAS_CHAVE = {
    "estagio": ["estágio", "estagio"],
    "bolsa": ["bolsa", "desconto"],
    "transferencia": ["transferir", "outra instituição", "aproveitam"],
    "tcc": ["tcc", "orientador"],
}


def _avaliar_sem_llm(pergunta: str) -> Avaliacao:
    texto = pergunta.lower()
    tema = next((t for t, chaves in PALAVRAS_CHAVE.items() if any(c in texto for c in chaves)), "outros")
    return Avaliacao(
        tema=tema,
        intencao_sugerida=f"duvida_{tema}",
        sentimento="neutro",
        sugestao_de_resposta=f"Criar a intenção 'duvida_{tema}' e uma resposta na base de conhecimento.",
    )


def _avaliar_com_llm(pergunta: str, cliente, modelo: str) -> Avaliacao:
    resposta = cliente.chat.completions.create(
        model=modelo,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": pergunta},
        ],
    )
    return Avaliacao(**json.loads(resposta.choices[0].message.content))


def avaliar_perguntas(perguntas: list[str]) -> pd.DataFrame:
    """Avalia cada pergunta e devolve um DataFrame com as sugestões de curadoria."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass

    cliente = None
    modelo = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    if os.getenv("OPENAI_API_KEY"):
        from openai import OpenAI

        cliente = OpenAI()

    linhas = []
    for pergunta in perguntas:
        origem = "llm" if cliente else "regra"
        try:
            avaliacao = _avaliar_com_llm(pergunta, cliente, modelo) if cliente else _avaliar_sem_llm(pergunta)
        except (ValidationError, json.JSONDecodeError):
            avaliacao, origem = _avaliar_sem_llm(pergunta), "regra (resposta do LLM inválida)"
        linhas.append({"pergunta": pergunta, **avaliacao.model_dump(), "origem": origem})
    return pd.DataFrame(linhas)


if __name__ == "__main__":
    from src.metricas import perguntas_sem_resposta

    df = pd.read_csv("data/conversas_ficticias.csv")
    top = perguntas_sem_resposta(df, top=10)
    print(avaliar_perguntas(top["mensagem"].tolist()).to_string(index=False))
