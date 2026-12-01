# Curadoria de Chatbot com Métricas

Ferramenta em Python que transforma a curadoria manual de um chatbot em métricas: lê as conversas, calcula fallback, transferência e resolução, mostra as perguntas que o bot não entende e usa um **LLM como avaliador** para sugerir novas intenções e respostas.

> Todos os dados são **fictícios**, de um chatbot de atendimento de uma faculdade inventada ("Faculdade Horizonte"). Nenhuma conversa real é usada.

## Resultado na base fictícia

500 conversas (250 antes e 250 depois da curadoria, que cobriu as dúvidas de **estágio** e **bolsa**):

| Período | Fallback | Transferência para humano | Resolução |
|---|---|---|---|
| Antes | 33,3% | 8,8% | 65,2% |
| Depois | 18,0% | 2,0% | 79,6% |

A curadoria de 2 temas reduziu o fallback em **15,3 pontos percentuais** e aumentou a resolução em **14,4 pontos**.

## Métricas

| Métrica | Como é calculada |
|---|---|
| Taxa de fallback | respostas "não entendi" ÷ total de respostas do bot |
| Taxa de transferência | conversas transferidas para humano ÷ total de conversas |
| Taxa de resolução | conversas encerradas sem transferência e sem fallback na última resposta ÷ total |
| Perguntas sem resposta | perguntas do usuário que levaram a fallback, por frequência |
| Fallback por semana | evolução semanal da taxa de fallback |

## Como funciona

```mermaid
flowchart LR
  A[Conversas CSV] --> B[Métricas<br/>pandas]
  B --> C[Painel<br/>Streamlit]
  B --> D[Perguntas sem resposta]
  D --> E[LLM avaliador<br/>gpt-4o-mini]
  E --> F[Sugestões de intenção<br/>e resposta]
  F --> C
```

O avaliador pede ao modelo um JSON com `tema`, `intencao_sugerida`, `sentimento` e `sugestao_de_resposta`, valida a resposta com **pydantic** e, se o JSON vier inválido ou não houver chave de API, usa uma classificação por palavras-chave. Assim o projeto roda sem custo.

## Estrutura

```text
├── app.py                  # painel Streamlit
├── src/
│   ├── gerar_dados.py      # gera a base fictícia de conversas
│   ├── metricas.py         # cálculo das métricas
│   └── avaliador_llm.py    # LLM como avaliador (com fallback sem custo)
├── tests/test_metricas.py  # testes com pytest
├── requirements.txt
└── .env.example
```

## Como rodar

```bash
git clone https://github.com/Denilza/chatbot-curadoria-metricas.git
cd chatbot-curadoria-metricas
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python -m src.gerar_dados     # cria data/conversas_ficticias.csv
python -m pytest -q           # roda os testes
streamlit run app.py          # abre o painel em http://localhost:8501
```

Para usar o LLM, copie `.env.example` para `.env` e preencha `OPENAI_API_KEY`. Sem chave, o painel funciona com a classificação por regras.

## Próximos passos

- Ler exportações reais de plataformas como IBM Watson Assistant (sem publicar os dados).
- Medir sentimento de todas as conversas com o LLM, não só das perguntas em fallback.
- Expor o avaliador como API (FastAPI) para ser chamado por um fluxo no n8n.

## Autora

**Denilza Lima** — Analista de Chatbot & IA Generativa · Design Conversacional · Automação com LLMs
