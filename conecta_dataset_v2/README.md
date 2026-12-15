# Artefato N2 – Project Management · versão com o dataset Conecta+ (378 tarefas)

Esta pasta contém a análise feita sobre o dataset em que o time é Renata, Tiago, Marina, Lucas, Patricia e Roberto
(378 tarefas, 15 sprints, 16 atas). Ela é independente do conteúdo da raiz do repositório, que usa outra versão do dataset.

| Arquivo | Conteúdo |
|---|---|
| `Relatorio_Analitico_PM_N2_FINAL.pdf` | Relatório final (12 páginas: corpo nas páginas 1–10, anexos de evidência nas 11–12) |
| `analise_artefato.py` | Script que reproduz todos os números do relatório (Python 3, só biblioteca padrão) |
| `dataset_artefato/` | Os 4 CSVs originais usados na análise |

## Como reproduzir

```bash
python3 analise_artefato.py
```

Principais resultados: 2% de chance de go-live em 31/07 com o ritmo atual (Monte Carlo, 20 mil cenários),
pico de carga individual de 173% com o time em no máximo 83%, custo real 23% acima do estimado (S1–S8),
R$ 36 mil em escopo que entrou sem passar pelo PM e 75% de chance de go-live em 14/08 com o plano proposto.
