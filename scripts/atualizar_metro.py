#!/usr/bin/env python3
"""Atualiza as 19 semanas de @rianrp no metrô. Execute com Python 3.

Sem GH_TOKEN, usa o calendário público. No Actions, consulta a API GraphQL
com o token temporário do próprio repositório. Não lê eventos individuais.
Os 133 retângulos da classe day seguem a ordem do SVG, coluna por coluna,
de cima para baixo. O último representa o dia mais recente.
"""
from datetime import date, timedelta, timezone, datetime
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

SVG = Path(__file__).resolve().parents[1] / "assets" / "codex-underground.svg"
DAYS = 19 * 7
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
# Na pixel art com fundo transparente, mantenha o nível zero visível nos temas claro e escuro.
COLORS = ("#568079", "#2dbd57", "#4bdf69", "#87ef99", "#ceffcf")
PIXEL = re.compile(r'(<rect class="day" [^>]*?fill=")#[a-fA-F0-9]{6}(")')
QUERY = """query {
  user(login: "rianrp") {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionLevel } }
      }
    }
  }
}"""


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if "data-date" in attr and "data-level" in attr:
            self.days[date.fromisoformat(attr["data-date"])] = int(attr["data-level"])


def contributions():
    if os.environ.get("GH_TOKEN"):
        data = subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + QUERY], timeout=45)
        calendar = json.loads(data)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        return {date.fromisoformat(day["date"]): LEVELS.index(day["contributionLevel"])
                for week in calendar["weeks"] for day in week["contributionDays"]}
    html = subprocess.check_output(["curl", "-fsSL", "--max-time", "30", "--retry", "2",
                                    "https://github.com/users/rianrp/contributions"])
    parser = Calendar()
    parser.feed(html.decode("utf-8"))
    return parser.days


def render(svg, days, today):
    # O calendário pode estar um dia atrás enquanto o GitHub agrega a atividade.
    last = max(day for day in days if day <= today)
    if last < today - timedelta(days=1):
        raise ValueError("Calendário desatualizado")
    first = last - timedelta(days=DAYS - 1)
    levels = [days[first + timedelta(days=i)] for i in range(DAYS)]
    if not all(level in range(len(COLORS)) for level in levels):
        raise ValueError("Nível de contribuição desconhecido")
    if len(PIXEL.findall(svg)) != DAYS:
        raise ValueError("Esperados 133 quadradinhos no nome")
    colors = iter(COLORS[level] for level in levels)
    result = PIXEL.sub(lambda m: m[1] + next(colors) + m[2], svg)
    ET.fromstring(result)
    print(f"{first} – {last} | {DAYS} dias | {sum(x > 0 for x in levels)} com contribuições")
    return result


if __name__ == "__main__":
    old = SVG.read_text(encoding="utf-8")
    new = render(old, contributions(), datetime.now(timezone.utc).date())
    if new != old:
        SVG.write_text(new, encoding="utf-8")
