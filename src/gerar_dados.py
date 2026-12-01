"""Gera uma base FICTÍCIA de conversas de um chatbot de atendimento educacional.

A "Faculdade Horizonte" é inventada. Nenhum dado real é usado.
São gerados dois períodos: "antes" da curadoria (mais fallback) e "depois".

Uso:
    python -m src.gerar_dados            # grava data/conversas_ficticias.csv
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

INTENCOES = {
    "matricula": ["Como faço minha matrícula?", "Qual o prazo de rematrícula?", "Onde confirmo a matrícula?"],
    "mensalidade": ["Qual o valor da mensalidade?", "Como emito o boleto?", "Posso parcelar a mensalidade atrasada?"],
    "segunda_chamada": ["Perdi a prova, como peço segunda chamada?", "Qual a taxa da segunda chamada?"],
    "calendario": ["Quando começam as aulas?", "Qual o calendário de provas?", "Quando são as férias?"],
    "historico": ["Como peço meu histórico escolar?", "Quanto tempo demora a declaração de matrícula?"],
    "acesso_portal": ["Não consigo entrar no portal do aluno", "Esqueci a senha do portal"],
}

# Perguntas que o bot ainda não sabe responder (viram fallback)
FORA_DA_BASE = {
    "estagio": ["Como cadastro meu estágio obrigatório?", "Quem assina o termo de estágio?"],
    "bolsa": ["Tem bolsa para quem trabalha?", "Como funciona o desconto para irmãos?"],
    "transferencia": ["Quero transferir meu curso de outra faculdade", "Aproveitam disciplinas de outra instituição?"],
    "tcc": ["Qual o prazo de entrega do TCC?", "Como escolho orientador do TCC?"],
}

RESPOSTA_FALLBACK = "Desculpe, não entendi. Pode reformular sua pergunta?"
FRASES_NEGATIVAS = ["Já perguntei isso três vezes!", "Que atendimento ruim", "Quero falar com um humano"]
FRASES_POSITIVAS = ["Obrigado, ajudou muito!", "Perfeito, era isso", "Valeu!"]

# Parâmetros de cada período: chance de a pergunta estar fora da base
# e intenções que a curadoria passou a cobrir no período "depois"
PERIODOS = {
    "antes": {"inicio": date(2026, 9, 1), "prob_fora_base": 0.30, "cobertas": set()},
    "depois": {"inicio": date(2026, 10, 15), "prob_fora_base": 0.30, "cobertas": {"estagio", "bolsa"}},
}


def _gerar_conversa(rng: random.Random, conversa_id: str, dia: date, periodo: str) -> list[dict]:
    cfg = PERIODOS[periodo]
    linhas: list[dict] = []
    n_perguntas = rng.choice([1, 1, 2, 2, 3])
    falhas_seguidas = 0
    transferido = False

    for turno in range(n_perguntas):
        if rng.random() < cfg["prob_fora_base"]:
            tema = rng.choice(list(FORA_DA_BASE))
            pergunta = rng.choice(FORA_DA_BASE[tema])
            entendeu = tema in cfg["cobertas"]
        else:
            tema = rng.choice(list(INTENCOES))
            pergunta = rng.choice(INTENCOES[tema])
            entendeu = rng.random() > 0.05  # pequena taxa de erro mesmo em intenção conhecida

        confianca = round(rng.uniform(0.75, 0.98) if entendeu else rng.uniform(0.10, 0.45), 2)
        linhas.append(
            {
                "conversa_id": conversa_id,
                "data": dia.isoformat(),
                "periodo": periodo,
                "turno": turno + 1,
                "remetente": "usuario",
                "mensagem": pergunta,
                "intencao_real": tema,
                "intencao_detectada": tema if entendeu else "",
                "confianca": confianca,
            }
        )
        resposta = f"[resposta da base sobre {tema}]" if entendeu else RESPOSTA_FALLBACK
        linhas.append(
            {
                "conversa_id": conversa_id,
                "data": dia.isoformat(),
                "periodo": periodo,
                "turno": turno + 1,
                "remetente": "bot",
                "mensagem": resposta,
                "intencao_real": tema,
                "intencao_detectada": tema if entendeu else "",
                "confianca": confianca,
            }
        )
        falhas_seguidas = 0 if entendeu else falhas_seguidas + 1
        if falhas_seguidas >= 2:
            transferido = True
            break

    # mensagem final do usuário (sentimento)
    final = rng.choice(FRASES_NEGATIVAS) if (transferido or falhas_seguidas) else rng.choice(FRASES_POSITIVAS + [""])
    if final:
        linhas.append(
            {
                "conversa_id": conversa_id,
                "data": dia.isoformat(),
                "periodo": periodo,
                "turno": len(linhas) // 2 + 1,
                "remetente": "usuario",
                "mensagem": final,
                "intencao_real": "encerramento",
                "intencao_detectada": "encerramento",
                "confianca": 0.9,
            }
        )
    for linha in linhas:
        linha["transferido"] = transferido
    return linhas


def gerar_base(n_conversas_por_periodo: int = 250, semente: int = 42) -> pd.DataFrame:
    """Retorna um DataFrame com uma linha por mensagem."""
    rng = random.Random(semente)
    linhas: list[dict] = []
    for periodo, cfg in PERIODOS.items():
        for i in range(n_conversas_por_periodo):
            dia = cfg["inicio"] + timedelta(days=rng.randint(0, 41))
            linhas.extend(_gerar_conversa(rng, f"{periodo[:3]}-{i:04d}", dia, periodo))
    return pd.DataFrame(linhas)


if __name__ == "__main__":
    destino = Path("data/conversas_ficticias.csv")
    destino.parent.mkdir(parents=True, exist_ok=True)
    df = gerar_base()
    df.to_csv(destino, index=False)
    print(f"{df['conversa_id'].nunique()} conversas e {len(df)} mensagens gravadas em {destino}")
