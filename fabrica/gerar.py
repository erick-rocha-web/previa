#!/usr/bin/env python3
"""Gera a prévia de um negócio a partir de fabrica/leads/<slug>.json.

Uso: python3 fabrica/gerar.py <slug> [<slug> ...]   (ou --todos)
Saída: <slug>.html na raiz do repositório (o Pages serve em /previa/<slug>).
Opção --final: gera sem o selo de prévia e sem noindex (site do cliente).
"""
import json
import re
import sys
import urllib.parse
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

RAIZ = Path(__file__).resolve().parent.parent
FAB = RAIZ / "fabrica"

ICONES = {
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "pin": '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "wrench": '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.2L3 17.8V21h3.2l6.3-6.3a4 4 0 0 0 5.2-5.4l-2.6 2.6-2.4-.6-.6-2.4z"/>',
    "car": '<path d="M3 13l2-6h14l2 6v4H3z"/><path d="M3 13h18"/><circle cx="7.5" cy="17" r="1.5"/><circle cx="16.5" cy="17" r="1.5"/>',
    "gauge": '<path d="M3.5 17a9 9 0 1 1 17 0"/><path d="M12 14l4-4"/>',
    "disc": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/>',
    "battery": '<rect x="2" y="7" width="18" height="10" rx="2"/><path d="M22 11v2M6 10v4M10 10v4"/>',
    "bolt": '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
    "plug": '<path d="M9 2v6M15 2v6M6 8h12v4a6 6 0 0 1-12 0zM12 18v4"/>',
    "lamp": '<path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.7V17h8v-2.3A7 7 0 0 0 12 2z"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
    "home": '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    "drop": '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
    "tooth": '<path d="M7 3c-2.5 0-4 2-4 4.5 0 3 1.5 4.5 2 7 .5 3 1 6.5 2.5 6.5S9.5 17 12 17s3 4 4.5 4 1.5-3.5 2-6.5c.5-2.5 2-4 2-7C20.5 5 19 3 16.5 3c-2 0-2.5 1-4.5 1S9 3 7 3z"/>',
    "sparkle": '<path d="M12 3l2 5.5 5.5 2-5.5 2L12 18l-2-5.5-5.5-2 5.5-2z"/><path d="M19 17l.8 2.2L22 20l-2.2.8L19 23l-.8-2.2L16 20l2.2-.8z"/>',
    "smile": '<circle cx="12" cy="12" r="9"/><path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01"/>',
    "scissors": '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M8.5 7.5 20 18M8.5 16.5 20 6"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/>',
    "heart": '<path d="M12 21s-8-5.3-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 5.7-8 11-8 11z"/>',
    "star": '<path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "square": '<rect x="4" y="4" width="16" height="16" rx="1"/><path d="M4 12h16M12 4v16"/>',
    "whats": '<path d="M21 12a9 9 0 0 1-13.5 7.8L3 21l1.3-4.4A9 9 0 1 1 21 12z"/><path d="M9 9.5c0 3 2.5 5.5 5.5 5.5l1-1.5-2-1-1 .8a4 4 0 0 1-2-2l.8-1-1-2z" fill="currentColor" stroke="none"/>',
}


def icon(nome, tam=24, cor="currentColor"):
    corpo = ICONES.get(nome, ICONES["check"])
    return (f'<svg width="{tam}" height="{tam}" viewBox="0 0 24 24" fill="none" stroke="{cor}" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{corpo}</svg>')


def carregar_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def iniciais(nome):
    palavras = [w for w in re.split(r"\s+", nome) if w and w[0].isalnum() and w.lower() not in {"de", "da", "do", "dos", "das", "e"}]
    return "".join(w[0] for w in palavras[:2]).upper() or nome[:1].upper()


def gerar(slug, final=False):
    lead = carregar_json(FAB / "leads" / f"{slug}.json")
    nichos = carregar_json(FAB / "nichos.json")
    n = dict(nichos[lead["nicho"]])
    if lead.get("categoria"):
        n["categoria"] = lead["categoria"]
    tel = re.sub(r"\D", "", lead["telefone"])
    tel_full = tel if tel.startswith("55") and len(tel) > 11 else "55" + tel
    msg = n.get("wa_msg", "Olá! Vi o site e gostaria de mais informações.")
    wa_link = f"https://wa.me/{tel_full}?text={urllib.parse.quote(msg)}"
    nota = lead.get("nota")
    nome = lead["nome"]
    schema = {
        "@context": "https://schema.org",
        "@type": n.get("schema", "LocalBusiness"),
        "name": nome,
        "telephone": "+" + tel_full,
        "address": {"@type": "PostalAddress", "streetAddress": lead["endereco"],
                    "addressLocality": lead["cidade"], "addressRegion": lead["uf"], "addressCountry": "BR"},
    }
    ctx = dict(
        lead,
        n=n,
        t=n["tema"],
        previa=not final,
        nome_curto=lead.get("nome_curto", nome),
        iniciais=iniciais(nome),
        tel_full=tel_full,
        wa_link=wa_link,
        nota=nota,
        nota_txt=(f"{nota:.1f}".replace(".", ",") if nota else ""),
        sub=n["sub"].format(cidade=lead["cidade"], nome=nome),
        map_q=urllib.parse.quote(f'{lead["cidade"]} - {lead["uf"]}' if lead.get("sem_endereco") else f'{nome}, {lead["endereco"]}'),
        maps_url=lead.get("maps_url", "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(f'{nome} {lead["cidade"]}')),
        horarios=lead.get("horarios", []),
        schema=json.dumps(schema, ensure_ascii=False),
        icon=icon,
    )
    env = Environment(loader=FileSystemLoader(str(FAB)), autoescape=True)
    html = env.get_template(n.get("modelo", "modelo-pagina-unica.html")).render(**ctx)
    destino = RAIZ / f"{slug}.html"
    destino.write_text(html, encoding="utf-8")
    return destino


if __name__ == "__main__":
    args = sys.argv[1:]
    final = "--final" in args
    args = [a for a in args if a != "--final"]
    if "--todos" in args:
        args = [p.stem for p in (FAB / "leads").glob("*.json")]
    for s in args:
        print(gerar(s, final=final))
