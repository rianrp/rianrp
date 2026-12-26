#!/usr/bin/env python3
"""Gera assets/cidade.svg: um prédio por mês de contribuições no GitHub e um
herói original balançando entre eles. Só usa a biblioteca padrão e o `gh`.

Uso: python3 scripts/gerar_cidade.py SEU_LOGIN [saida.svg] [pt|en]
"""
import collections, datetime, json, math, random, subprocess, sys

LOGIN = sys.argv[1]
SAIDA = sys.argv[2] if len(sys.argv) > 2 else "assets/cidade.svg"
IDIOMA = sys.argv[3] if len(sys.argv) > 3 else "pt"
TXT = {
    "pt": dict(meses="jan fev mar abr mai jun jul ago set out nov dez", placa="feito com Claude",
               rodape="{} contribuições em 12 meses", rotulo="Cidade de contribuições de {}: {} nos últimos 12 meses", mil="."),
    "en": dict(meses="jan feb mar apr may jun jul aug sep oct nov dec", placa="made with Claude",
               rodape="{} contributions in 12 months", rotulo="{}'s contribution city: {} in the last 12 months", mil=","),
}[IDIOMA]
MESES = TXT["meses"].split()

W, H, CHAO = 900, 506, 350
N, PASSO, LARG, X0 = 12, 71, 56, 31
ALT_MAX, ALT_MIN = 190, 30
ESC = 1.3                          # tamanho do herói
T_SALTO, T_POUSO = 0.85, 0.35      # segundos no ar / parado no telhado
AMOSTRAS = 12                      # quadros por salto


def buscar():
    q = ("query($l:String!){user(login:$l){contributionsCollection{"
         "contributionCalendar{weeks{contributionDays{date contributionCount contributionLevel}}}}}}")
    r = subprocess.run(["gh", "api", "graphql", "-f", "query=" + q, "-f", "l=" + LOGIN],
                       check=True, capture_output=True, text=True)
    semanas = json.loads(r.stdout)["data"]["user"]["contributionsCollection"][
        "contributionCalendar"]["weeks"]
    dias = [d for s in semanas for d in s["contributionDays"]]
    m = collections.Counter()
    for d in dias:
        m[d["date"][:7]] += d["contributionCount"]
    return sorted(m.items())[-N:], dias


NIVEL = {"NONE": "#1c232c", "FIRST_QUARTILE": "#0e4429", "SECOND_QUARTILE": "#006d32",
         "THIRD_QUARTILE": "#26a641", "FOURTH_QUARTILE": "#39d353"}


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") if v else "0"


dados, dias = buscar()
maior = max(v for _, v in dados) or 1
random.seed(7)
predios = []
for i, (mes, v) in enumerate(dados):
    h = ALT_MIN + (ALT_MAX - ALT_MIN) * v / maior  # base fixa + parte proporcional
    predios.append(dict(mes=mes, x=X0 + i * PASSO, y=CHAO - h, h=h, v=v,
                        nome=MESES[int(mes[5:]) - 1], cx=X0 + i * PASSO + LARG / 2))

# ---------- trajetória: entra pela esquerda, pousa em cada telhado, sai pela direita
pontos = [(-50, 120)] + [(p["cx"], p["y"]) for p in predios] + [(W + 50, 90)]
quadros = []     # (t, x, y, rot, ancora, no_ar)
pousos, t = [], 0.0
for i in range(len(pontos) - 1):
    (xa, ya), (xb, yb) = pontos[i], pontos[i + 1]
    topo = max(34, min(ya, yb) - 40)
    # Bézier quadrática cujo ápice passa pelo ponto "topo"
    cy = 2 * topo - (ya + yb) / 2
    anc = (xb + 22, -12)
    giro = 360 if i % 4 == 2 else 0
    for k in range(AMOSTRAS + 1):
        u = k / AMOSTRAS
        x = xa + (xb - xa) * u
        y = (1 - u) ** 2 * ya + 2 * u * (1 - u) * cy + u * u * yb
        rot = giro * (u * u * (3 - 2 * u)) if giro else 24 * math.sin(2 * math.pi * u)
        quadros.append((t + u * T_SALTO, x, y, rot, anc, True))
    t += T_SALTO
    if i < N:
        pousos.append(t)
        quadros.append((t + 0.001, xb, yb, 0, anc, False))
        t += T_POUSO
        quadros.append((t - 0.001, xb, yb, 0, anc, False))
DUR = t
kt = ";".join(f(min(1, q[0] / DUR)) for q in quadros)


def anim(attr, vals, extra=""):
    return (f'<animate attributeName="{attr}" dur="{DUR:.2f}s" repeatCount="indefinite" '
            f'keyTimes="{kt}" values="{";".join(vals)}"{extra}/>')


def n1(v):
    return f"{v:.1f}"


o = []
a = o.append
total = f'{sum(p["v"] for p in predios):,}'.replace(",", TXT["mil"])
a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
  f'role="img" aria-label="{TXT["rotulo"].format(LOGIN, total)}">')
a('''<defs>
<linearGradient id="ceu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d1117"/><stop offset=".55" stop-color="#0d1a1c"/><stop offset=".72" stop-color="#0f3324"/></linearGradient>
<radialGradient id="halo"><stop offset="0" stop-color="#39d353" stop-opacity=".3"/><stop offset="1" stop-color="#39d353" stop-opacity="0"/></radialGradient>
<clipPath id="q"><rect width="900" height="506" rx="14"/></clipPath>
</defs>
<style>
text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-weight:700}
.parado{display:none}
@media (prefers-reduced-motion:reduce){.vivo{display:none}.parado{display:inline}}
</style>
<g clip-path="url(#q)"><rect width="900" height="506" fill="url(#ceu)"/>''')
# estrelas quadradas, como dias do calendário
for _ in range(60):
    x, y, l = random.uniform(0, W), random.uniform(4, 215), random.choice([2, 2, 3, 4])
    cor = random.choice(["#39d353", "#26a641", "#8b949e", "#e6edf3"])
    a(f'<rect x="{x:.0f}" y="{y:.0f}" width="{l}" height="{l}" rx=".6" fill="{cor}" opacity=".7"><animate attributeName="opacity" '
      f'values=".8;.15;.8" dur="{random.uniform(2, 5):.1f}s" repeatCount="indefinite"/></rect>')
# lua montada com quadradinhos de contribuição
LX, LY, LR = 140, 92, 50
a(f'<circle cx="{LX}" cy="{LY}" r="105" fill="url(#halo)"/>')
for gx in range(-5, 6):
    for gy in range(-5, 6):
        if math.hypot(gx, gy) <= 4.6:
            cratera = math.hypot(gx + 1.6, gy + 1.4) < 1.3 or math.hypot(gx - 1.8, gy - 1.6) < 1.6
            cor = random.choice(["#26a641", "#2fb84a"]) if cratera else random.choice(["#7ee787", "#9bf0a3", "#aff5b4"])
            a(f'<rect x="{LX + gx * 11 - 4.5}" y="{LY + gy * 11 - 4.5}" width="9" height="9" rx="2" fill="{cor}"/>')
# constelação: um grafo de commits com branches e merges
a('<g fill="none" stroke-width="2.5" stroke-linecap="round" opacity=".55">'
  '<path d="M290 92H860" stroke="#58a6ff"/><path d="M350 92C375 92 375 52 400 52H530C555 52 555 92 580 92" stroke="#a371f7"/>'
  '<path d="M620 92C645 92 645 128 670 128H740C765 128 765 92 790 92" stroke="#f778ba"/></g>')
for x, y, c in [(290, 92, "#58a6ff"), (350, 92, "#58a6ff"), (410, 52, "#a371f7"), (465, 52, "#a371f7"), (520, 52, "#a371f7"),
                (470, 92, "#58a6ff"), (580, 92, "#a371f7"), (620, 92, "#58a6ff"), (680, 128, "#f778ba"), (730, 128, "#f778ba"),
                (790, 92, "#f778ba"), (860, 92, "#58a6ff")]:
    a(f'<circle cx="{x}" cy="{y}" r="5" fill="#0d1117" stroke="{c}" stroke-width="2.5"/>')
a('<g font-size="10" opacity=".8"><text x="290" y="112" fill="#58a6ff">main</text><text x="438" y="40" fill="#a371f7">feature</text>'
  '<text x="690" y="148" fill="#f778ba">fix</text></g>')
# bairro ao fundo, em blocos na grade
x = 0
while x < W:
    w, h = random.choice([26, 39, 52]), random.randint(4, 11) * 13
    a(f'<path d="M{x} {CHAO}V{CHAO - h}H{x + w}V{CHAO}Z" fill="#10261f"/>')
    for _ in range(3):
        a(f'<rect x="{x + random.randrange(0, w - 12, 13) + 4}" y="{CHAO - h + 13 * random.randint(0, h // 13 - 1) + 4}" width="6" height="6" rx="1" fill="#1b4a31"/>')
    x += w

# plaquinha com a assinatura, atrás dos prédios mais baixos
a(f'<path d="M440 196V{CHAO}M550 196V{CHAO}" stroke="#3d444d" stroke-width="4"/>'
  '<rect x="405" y="164" width="180" height="34" rx="6" fill="#161b22" stroke="#e8794a" stroke-width="2"/>'
  f'<text x="495" y="186" font-size="14" text-anchor="middle" fill="#ffb48c">{TXT["placa"]}</text>')

for i, p in enumerate(predios):
    x, y, h, ini = p["x"], p["y"], p["h"], pousos[i] / DUR
    a(f'<rect x="{x}" y="{y:.1f}" width="{LARG}" height="{h:.1f}" fill="#161b22" stroke="#3d444d" stroke-width="1.2"/>')
    a(f'<rect x="{x - 3}" y="{y - 1:.1f}" width="{LARG + 6}" height="5" rx="1.5" fill="#39d353"/>')
    # janelas: cada uma tem a cor de um dia real daquele mês
    cores = [NIVEL[d["contributionLevel"]] for d in dias if d["date"].startswith(p["mes"])]
    wy, k = y + 28, 0
    while wy < CHAO - 11:
        for c in range(4):
            a(f'<rect x="{x + 6.5 + c * 11.3:.1f}" y="{wy:.1f}" width="9" height="9" rx="2" fill="{cores[k % len(cores)]}"/>')
            k += 1
        wy += 11.5
    # brilho e onda de impacto quando o herói pousa
    ks = f"0;{f(ini - .0005)};{f(ini)};{f(min(.9999, ini + .06))};1"
    a(f'<rect class="vivo" x="{x}" y="{y:.1f}" width="{LARG}" height="{h:.1f}" fill="#7ee787" opacity="0">'
      f'<animate attributeName="opacity" dur="{DUR:.2f}s" repeatCount="indefinite" keyTimes="{ks}" values="0;0;.45;0;0"/></rect>')
    a(f'<ellipse class="vivo" cx="{p["cx"]}" cy="{y:.1f}" rx="6" ry="3" fill="none" stroke="#aff5b4" stroke-width="2" opacity="0">'
      f'<animate attributeName="opacity" dur="{DUR:.2f}s" repeatCount="indefinite" keyTimes="{ks}" values="0;0;1;0;0"/>'
      f'<animate attributeName="rx" dur="{DUR:.2f}s" repeatCount="indefinite" keyTimes="{ks}" values="6;6;6;40;6"/></ellipse>')
    a(f'<text x="{p["cx"]}" y="{y + 20:.1f}" font-size="14" text-anchor="middle" fill="#f0f6fc">{p["v"]}</text>')
# ---------- chão: o calendário real de contribuições; o mês acende quando o herói pousa
a(f'<rect y="{CHAO}" width="{W}" height="{H - CHAO}" fill="#0d1117"/><rect y="{CHAO}" width="{W}" height="2" fill="#3d444d"/>')
for p in predios:
    a(f'<text x="{p["cx"]}" y="{CHAO + 19}" font-size="13" text-anchor="middle" fill="#c9d1d9">{p["nome"]}</text>')
d0 = datetime.date.fromisoformat(dias[0]["date"])
dom0 = d0 - datetime.timedelta(days=(d0.weekday() + 1) % 7)
acesos = collections.defaultdict(list)
for d in dias:
    n = (datetime.date.fromisoformat(d["date"]) - dom0).days
    gx, gy = 79 + n // 7 * 14, CHAO + 32 + n % 7 * 14
    a(f'<rect x="{gx}" y="{gy}" width="11" height="11" rx="2" fill="{NIVEL[d["contributionLevel"]]}"/>')
    acesos[d["date"][:7]].append(f"M{gx} {gy}h11v11h-11z")
for i, p in enumerate(predios):
    ini, fim = pousos[i] / DUR, (pousos[i] + T_POUSO + T_SALTO * .8) / DUR
    a(f'<path class="vivo" d="{"".join(acesos[p["mes"]])}" fill="#fff" fill-opacity=".12" stroke="#f0f6fc" stroke-width="1.3" opacity="0">'
      f'<animate attributeName="opacity" dur="{DUR:.2f}s" repeatCount="indefinite" calcMode="discrete" '
      f'keyTimes="0;{f(ini)};{f(fim)}" values="0;1;0"/></path>')
a(f'<text x="{W / 2}" y="{H - 10}" font-size="11" text-anchor="middle" fill="#8b949e">{TXT["rodape"].format(total)}</text>')

# ---------- herói original: balão de conversa com brilho e lenço roxo (pés em 0,0)
OLHOS = ('<ellipse cx="-3" cy="-17" rx="2.6" ry="3.8" fill="#2a1a14"/><ellipse cx="6" cy="-17" rx="2.6" ry="3.8" fill="#2a1a14"/>'
         '<circle cx="-2.2" cy="-18.4" r="1" fill="#fff"/><circle cx="6.8" cy="-18.4" r="1" fill="#fff"/>'
         '<path d="M-.5 -11.5Q1.5 -9.5 3.5 -11.5" stroke="#2a1a14" stroke-width="1.4" fill="none" stroke-linecap="round"/>')
CORPO = ('<path d="M-6 -30H9Q17 -30 17 -22V-13Q17 -5 9 -5H-3L-12 1L-10 -6Q-14 -8 -14 -13V-22Q-14 -30 -6 -30Z" fill="#e8794a"/>'
         '<path d="M-7 -27.5H7" stroke="#ffb48c" stroke-width="2" stroke-linecap="round"/>'
         '<circle cx="-7.5" cy="-14" r="1.9" fill="#ffab8a"/><circle cx="10.5" cy="-14" r="1.9" fill="#ffab8a"/>'
         '<path d="M1.5 -45Q2.5 -39.5 8 -38.5Q2.5 -37.5 1.5 -32Q.5 -37.5 -5 -38.5Q.5 -39.5 1.5 -45Z" fill="#ffe2b8">'
         '<animate attributeName="opacity" values="1;.45;1" dur="1.4s" repeatCount="indefinite"/></path>')
LENCO = ('<path d="M-9 -9Q-20 -14 -27 -7Q-20 -8 -25 -1Q-16 -6 -9 -6Z" fill="#a371f7">'
         '<animate attributeName="d" dur=".5s" repeatCount="indefinite" values="M-9 -9Q-20 -14 -27 -7Q-20 -8 -25 -1Q-16 -6 -9 -6Z;'
         'M-9 -9Q-19 -6 -28 -12Q-22 -7 -28 -5Q-17 -2 -9 -6Z;M-9 -9Q-20 -14 -27 -7Q-20 -8 -25 -1Q-16 -6 -9 -6Z"/></path>'
         '<rect x="-13" y="-9.5" width="29" height="4.5" rx="2.2" fill="#a371f7"/>')
MEMBRO = 'stroke="#cf6238" stroke-width="4.5" stroke-linecap="round" fill="none"'
NO_AR = f'{LENCO}<path d="M14 -20L17 -33M-12 -15L-19 -21M-4 -7L-12 -1M6 -7L12 -3L8 2" {MEMBRO}/>{CORPO}{LENCO.split("</path>")[1]}{OLHOS}'
AGACHADO = (f'<g transform="translate(0 3)">{LENCO}<path d="M-6 -8L-13 -8L-11 -4M8 -8L16 -8L14 -4M15 -14L21 -9M-12 -13L-18 -10" {MEMBRO}/>'
            f'{CORPO}{LENCO.split("</path>")[1]}{OLHOS}</g>')

# a teia sai da mão, que gira junto com o corpo (centro de giro em 0,-16)
def mao(q):
    r = math.radians(q[3])
    dx, dy = 17 * ESC, -17 * ESC
    return q[1] + dx * math.cos(r) - dy * math.sin(r), q[2] - 16 * ESC + dx * math.sin(r) + dy * math.cos(r)


maos = [mao(q) for q in quadros]
visivel = ["1" if q[5] else "0" for q in quadros]
invis = ["0" if q[5] else "1" for q in quadros]
disc = ' calcMode="discrete"'
a('<g class="vivo">')
a('<line stroke="#f4f1ff" stroke-width="1.8" stroke-linecap="round" x1="-99" y1="-99" x2="-99" y2="-99">'
  + anim("x1", [n1(m[0]) for m in maos]) + anim("y1", [n1(m[1]) for m in maos])
  + anim("x2", [n1(q[4][0]) for q in quadros], disc) + anim("y2", [n1(q[4][1]) for q in quadros], disc)
  + anim("opacity", visivel, disc) + '</line>')
a('<g><animateTransform attributeName="transform" type="translate" '
  f'dur="{DUR:.2f}s" repeatCount="indefinite" keyTimes="{kt}" values="{";".join(n1(q[1]) + " " + n1(q[2]) for q in quadros)}"/>')
a(f'<g transform="scale({ESC})"><g opacity="1">{anim("opacity", visivel, disc)}<g><animateTransform attributeName="transform" type="rotate" '
  f'dur="{DUR:.2f}s" repeatCount="indefinite" keyTimes="{kt}" values="{";".join(n1(q[3]) + " 0 -16" for q in quadros)}"/>{NO_AR}</g></g>')
a(f'<g opacity="0">{anim("opacity", invis, disc)}{AGACHADO}</g></g></g></g>')
alto = max(predios, key=lambda p: p["v"])
a(f'<g class="parado" transform="translate({alto["cx"]} {alto["y"]:.1f}) scale({ESC})">{AGACHADO}</g>')
a('</g></svg>')
open(SAIDA, "w", encoding="utf-8").write("\n".join(o))
print(SAIDA, f"{DUR:.1f}s", dados)
