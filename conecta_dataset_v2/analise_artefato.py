"""Análise do Projeto Conecta+ — Artefato Project Management N2.

Roda com Python 3 puro (sem pandas), a partir da pasta do projeto:
    python3 analise_artefato.py

Cada bloco imprime os números usados no relatório.
"""
import csv
import random
import re
import statistics as st
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

PASTA = Path(__file__).parent / "dataset_artefato"
CAP_SPRINT = 80  # 40h/semana x sprint de 2 semanas
SPRINTS_EXEC = range(1, 10)
SPRINTS_FUT = range(10, 16)

tarefas = list(csv.DictReader(open(PASTA / "dataset_tarefas.csv", encoding="utf-8")))
time = {r["membro"]: r for r in csv.DictReader(open(PASTA / "dataset_time.csv", encoding="utf-8"))}
atas = list(csv.DictReader(open(PASTA / "dataset_atas.csv", encoding="utf-8")))
backlog_txt = (PASTA / "dataset_backlog.csv").read_text(encoding="utf-8").splitlines()
pessoas = list(time)
custo_h = {p: float(time[p]["custo_hora"]) for p in pessoas}

num = lambda v: float(v) if v not in ("", None) else 0.0
spr = lambda t: int(t["sprint"])
dt = lambda v: date.fromisoformat(v) if v else None


def titulo(txt):
    print("\n" + "=" * 70 + f"\n{txt}\n" + "=" * 70)


# ---------------------------------------------------------------- 0. DADOS
titulo("0. DIAGNÓSTICO DOS DADOS")
print("tarefas:", len(tarefas), "| sprints:", sorted({spr(t) for t in tarefas}))
print("status sprints 1-9:", Counter(t["status"] for t in tarefas if spr(t) <= 9))
print("início real < previsto:", sum(1 for t in tarefas if t["data_inicio_real"] and t["data_inicio_real"] < t["data_inicio_prevista"]))
print("horas gastas múltiplas de 10 (suspeitas):", sum(1 for t in tarefas if num(t["horas_gastas"]) and num(t["horas_gastas"]) % 10 == 0))
print("Done sem data real:", sum(1 for t in tarefas if t["status"] == "Done" and not t["data_fim_real"]))
bl = []
for linha in backlog_txt[1:]:
    campos = linha.split(",")
    if len(campos) != 5:
        print("linha de backlog inválida (descartada):", repr(linha))
        continue
    bl.append(dict(zip(["sprint", "inicio", "add", "imp_abertos", "imp_resolvidos"], map(int, campos))))
sp_done = {s: sum(int(t["story_points"]) for t in tarefas if spr(t) == s and t["status"] == "Done") for s in SPRINTS_EXEC}
print("velocidade (SP Done):", sp_done, "| ata S8 diz 18 pontos")

# ---------------------------------------------------------------- 1. PREVER
titulo("1. PREVER — vamos entregar nas 6 sprints restantes?")
restante_sp = sum(int(t["story_points"]) for t in tarefas if t["status"] != "Done")
restante_h = sum(num(t["horas_estimadas"]) for t in tarefas if t["status"] != "Done")
print(f"SP restantes: {restante_sp} | horas estimadas restantes: {restante_h:.0f}")
print("SP necessários por sprint para fechar em 6:", round(restante_sp / 6, 1))


def monte_carlo(historico, alvo, n=20_000, fator=1.0, seed=42):
    """Sorteia a velocidade de cada sprint futura entre as já observadas.
    Devolve a chance de terminar em até 6, 7 e 8 sprints (31/07, 14/08, 28/08)."""
    rnd = random.Random(seed)
    dur = []
    for _ in range(n):
        feito, k = 0, 0
        while feito < alvo and k < 40:
            feito += rnd.choice(historico) * fator
            k += 1
        dur.append(k)
    return {s: sum(d <= s for d in dur) / n for s in (6, 7, 8)}


# Itens que não são necessários para o go-live (levados para depois): 13 SP
POS_GOLIVE = ("Integracao final BI", "Coleta e analise de dados de uso real", "PIX automatico",
              "Conclusao integracao WhatsApp", "Modificar regra de frete gratis",
              "Novo campo busca por cor", "Dashboard executivo - Carlos")
cortadas = [t for t in tarefas if t["status"] != "Done" and t["titulo"].startswith(POS_GOLIVE)]
corte = sum(int(t["story_points"]) for t in cortadas)

ult5 = [sp_done[s] for s in range(5, 10)]
todos = list(sp_done.values())
fmt = lambda d: " | ".join(f"<= {s} sprints: {p:.0%}" for s, p in d.items())
print("[ritmo das últimas 5 sprints]   ", fmt(monte_carlo(ult5, restante_sp)))
print("[ritmo das 9 sprints, otimista] ", fmt(monte_carlo(todos, restante_sp)))
print(f"[levando {corte} SP p/ pós-go-live]", fmt(monte_carlo(ult5, restante_sp - corte)))
print("[sem repor o Lucas, -1/6]       ", fmt(monte_carlo(ult5, restante_sp, fator=5 / 6)))
# Corte ampliado: além dos 13 SP, levar o módulo de aprovações B2B (prioridade Crítica: exige aceite do sponsor)
b2b = [t for t in tarefas if t["status"] != "Done" and "aprovacoes" in t["titulo"]]
corte_b2b = corte + sum(int(t["story_points"]) for t in b2b)
print(f"[corte ampliado {corte_b2b} SP (+ B2B)]  ", fmt(monte_carlo(ult5, restante_sp - corte_b2b)), "| tarefas B2B:", [t["task_id"] for t in b2b])
# Teste de estresse: e se o ritmo continuar no das últimas 3 sprints (22, 19, 16)?
ult3 = [sp_done[s] for s in range(7, 10)]
for nome, alvo in [("escopo atual", restante_sp), (f"corte {corte} SP", restante_sp - corte), (f"corte {corte_b2b} SP", restante_sp - corte_b2b), ("corte 39 SP", restante_sp - 39)]:
    print(f"  [ritmo últimas 3 sprints, {nome:13s}]", fmt(monte_carlo(ult3, alvo)))
print("  [ritmo últimas 5 sprints, corte 39 SP   ]", fmt(monte_carlo(ult5, restante_sp - 39)))

# variáveis associadas ao atraso
atr = [(t, (dt(t["data_fim_real"]) - dt(t["data_fim_prevista"])).days) for t in tarefas if t["data_fim_real"]]
def media_atraso(filtro):
    v = [d for t, d in atr if filtro(t)]
    return round(st.mean(v), 2) if v else None, len(v)
print("atraso médio (dias) geral:", media_atraso(lambda t: True))
for nome, f in [("retrabalho=Sim", lambda t: t["retrabalho"] == "Sim"), ("retrabalho=Nao", lambda t: t["retrabalho"] == "Nao"),
                ("escopo=Sim", lambda t: t["mudanca_escopo"] == "Sim"), ("escopo=Nao", lambda t: t["mudanca_escopo"] == "Nao"),
                ("impedimento>0", lambda t: num(t["impedimentos"]) > 0), ("impedimento=0", lambda t: num(t["impedimentos"]) == 0),
                ("com dependência", lambda t: bool(t["dependencias"])), ("sem dependência", lambda t: not t["dependencias"])]:
    print(f"  {nome:16s}", media_atraso(f))
drift = {s: round(st.mean([d for t, d in atr if spr(t) == s]), 2) for s in SPRINTS_EXEC}
print("schedule drift médio por sprint (dias):", drift)

# ---------------------------------------------------------------- 2. OTIMIZAR
titulo("2. OTIMIZAR — carga, custo, bus factor e cenários")
horas = defaultdict(float)
for t in tarefas:
    horas[(spr(t), t["responsavel"])] += num(t["horas_gastas"])
for p in pessoas:
    print(f"{p:9s}", [round(horas[(s, p)]) for s in range(1, 9)], "| pico", f"{max(horas[(s, p)] for s in range(1, 9)) / CAP_SPRINT:.0%}")
print("time % capacidade:", [f"{sum(horas[(s, p)] for p in pessoas) / (CAP_SPRINT * len(pessoas)):.0%}" for s in range(1, 9)])

ate8 = [t for t in tarefas if spr(t) <= 8]
for p in pessoas:
    e = sum(num(t["horas_estimadas"]) for t in ate8 if t["responsavel"] == p) * custo_h[p]
    g = sum(num(t["horas_gastas"]) for t in ate8 if t["responsavel"] == p) * custo_h[p]
    print(f"custo {p:9s} est R${e:,.0f} real R${g:,.0f} ({g / e - 1:+.0%})")
e = sum(num(t["horas_estimadas"]) * custo_h[t["responsavel"]] for t in ate8)
g = sum(num(t["horas_gastas"]) * custo_h[t["responsavel"]] for t in ate8)
print(f"custo TIME S1-8: est R${e:,.0f} real R${g:,.0f} ({g / e - 1:+.0%})")
for s in range(1, 9):
    es = sum(num(t["horas_estimadas"]) * custo_h[t["responsavel"]] for t in ate8 if spr(t) == s)
    gs = sum(num(t["horas_gastas"]) * custo_h[t["responsavel"]] for t in ate8 if spr(t) == s)
    print(f"  S{s}: {gs / es - 1:+.0%}" + ("  <-- acima de 15%" if gs / es - 1 > 0.15 else ""))

print("bus factor por tipo de trabalho (quem fez as tarefas):")
for tipo in sorted({t["tipo"] for t in tarefas}):
    c = Counter(t["responsavel"] for t in tarefas if t["tipo"] == tipo)
    print(f"  {tipo:15s}", dict(c), "| bus factor =", sum(1 for v in c.values() if v / sum(c.values()) >= 0.2))
crit_abertas = Counter(t["responsavel"] for t in tarefas if t["status"] != "Done" and t["prioridade"] == "Critica")
print("tarefas críticas abertas por pessoa:", crit_abertas)

luc = [t for t in tarefas if t["responsavel"] == "Lucas" and t["status"] != "Done"]
print(f"Lucas: {len(luc)} tarefas abertas, {sum(num(t['horas_estimadas']) for t in luc):.0f}h, sprints {sorted({spr(t) for t in luc})}")
fut = {p: [round(sum(num(t["horas_estimadas"]) for t in tarefas if spr(t) == s and t["responsavel"] == p)) for s in SPRINTS_FUT] for p in pessoas}
print("horas planejadas S10-S15:", fut)
fator_real = g / e
print(f"fator real/estimado histórico: {fator_real:.2f}")
print(f"Cenário A: levar {corte} SP para depois do go-live ({len(cortadas)} tarefas)")
hA = sum(num(t["horas_estimadas"]) for t in cortadas)
cA = sum(num(t["horas_estimadas"]) * custo_h[t["responsavel"]] for t in cortadas)
print(f"  libera {hA:.0f}h estimadas = R${cA:,.0f} (≈R${cA * fator_real:,.0f} pelo fator real/estimado)")
print("Cenário B: contratar analista de dados por 2 semanas (80h, R$140/h, 50% produtivo na 1a sprint)")
print(f"  custo R${80 * 140:,.0f} | horas úteis ~{80 * 0.5:.0f}h")

# ---------------------------------------------------------------- 3. MONITORAR
titulo("3. MONITORAR — sentimento das atas e custo de turnover")
NEG = ["cansad", "exaust", "sobrecarreg", "pesadelo", "irritad", "insustent", "falhei", "nao consigo", "atras", "problema",
       "quebr", "pior", "dificil", "limite", "transferencia", "stress", "pressao", "surpresa", "bug", "abatid", "serio", "pesado", "emergencia"]
POS = ["boa energia", "satisfeit", "tranquil", "positivo", "confiante", "entregou", "funcionando", "recorde", "bem", "anima", "melhor", "clareza", "ok"]
for a in atas:
    txt = a["resumo"].lower()
    n, p = sum(txt.count(w) for w in NEG), sum(txt.count(w) for w in POS)
    print(f"S{a['sprint']} {a['tipo_reuniao']:13s} neg={n:2d} pos={p:2d} saldo={p - n:+d}")
por_sprint = defaultdict(lambda: [0, 0])
for a in atas:
    txt = a["resumo"].lower()
    por_sprint[int(a["sprint"])][0] += sum(txt.count(w) for w in NEG)
    por_sprint[int(a["sprint"])][1] += sum(txt.count(w) for w in POS)
print("saldo por sprint:", {s: v[1] - v[0] for s, v in sorted(por_sprint.items())})
for nome in pessoas:
    sprints_alerta = sorted({int(a["sprint"]) for a in atas if re.search(nome + r"[^.]*?(cansad|exaust|sobrecarreg|irritad|limite|transferencia|nao consigo|insustent|abatid)", a["resumo"], re.I)})
    print(f"  [regra automática] sinais de desgaste associados a {nome}: sprints {sprints_alerta}")
# Revisão manual das atas (a regra acima erra): perde o "irritado" do Lucas na S5 e a fala
# "Migracao continua puxando" na S6, e marca falso positivo na S7 ("Lucas pegou parte").
SINAIS_LUCAS_REVISADOS = [3, 4, 5, 6, 8]
print("  [revisado à mão] sinais de desgaste do Lucas: sprints", SINAIS_LUCAS_REVISADOS, "-> pedido de transferência na S9")
sal_mes = custo_h["Lucas"] * 40 * 4.33
print(f"Lucas custo mensal equivalente: R${sal_mes:,.0f}")
print(f"turnover (premissa 50%-150% do custo anual): R${sal_mes * 12 * 0.5:,.0f} a R${sal_mes * 12 * 1.5:,.0f}")
print(f"rampa do substituto (2 sprints a 50%): R${2 * CAP_SPRINT * 0.5 * custo_h['Lucas']:,.0f} de produtividade perdida")

# ---------------------------------------------------------------- 4. GOVERNAR
titulo("4. GOVERNAR — tesoura aberta e custo do scope creep")
for b in bl:
    concl = sum(1 for t in tarefas if spr(t) == b["sprint"] and t["status"] == "Done")
    taxa = b["imp_resolvidos"] / b["imp_abertos"] if b["imp_abertos"] else None
    print(f"S{b['sprint']}: backlog {b['inicio']:3d} | +{b['add']:2d} | concluídas {concl:2d} | impedimentos {b['imp_abertos']:2d} resolvidos {b['imp_resolvidos']:2d}" + (f" ({taxa:.0%})" if taxa is not None else ""))
esc = [t for t in tarefas if t["mudanca_escopo"] == "Sim"]
pedinte = lambda t: (re.search(r"\(([^)]*/[^)]*)\)", t["titulo"]) or [None, "sem solicitante"])[1]
print("tarefas de mudança de escopo:", len(esc), Counter((pedinte(t), t["responsavel"]) for t in esc))
gasto_esc = sum(num(t["horas_gastas"]) * custo_h[t["responsavel"]] for t in esc)
h_esc = sum(num(t["horas_gastas"]) for t in esc)
pend_esc = sum(num(t["horas_estimadas"]) * custo_h[t["responsavel"]] for t in esc if t["status"] != "Done")
print(f"custo já gasto com escopo novo: {h_esc:.0f}h = R${gasto_esc:,.0f} | ainda a gastar (est.): R${pend_esc:,.0f}")
for quem in sorted({pedinte(t) for t in esc}):
    v = sum(num(t["horas_gastas"]) * custo_h[t["responsavel"]] for t in esc if pedinte(t) == quem)
    print(f"  {quem:16s} R${v:,.0f}")
print("retrabalho por sprint:", [sum(1 for t in tarefas if spr(t) == s and t["retrabalho"] == "Sim") for s in SPRINTS_EXEC])
print("% de tarefas com retrabalho:", [f"{sum(1 for t in tarefas if spr(t) == s and t['retrabalho'] == 'Sim') / sum(1 for t in tarefas if spr(t) == s):.1%}" for s in SPRINTS_EXEC])
for v in ("Sim", "Nao"):
    g = [t for t in tarefas if t["status"] == "Done" and t["mudanca_escopo"] == v]
    at = sum(1 for t in g if dt(t["data_fim_real"]) > dt(t["data_fim_prevista"]))
    print(f"mudanca_escopo={v}: {at}/{len(g)} tarefas entregues com atraso ({at / len(g):.1%})")

