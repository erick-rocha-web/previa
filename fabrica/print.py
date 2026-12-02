#!/usr/bin/env python3
"""Tira o print da prévia em formato de celular, para mandar no WhatsApp.

Uso: python3 fabrica/print.py <slug> [<slug> ...]
Saída: /home/claude/prints/<slug>.png (fora do repositório)
"""
import base64
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = Path("/home/claude/prints")
CHROME = "/usr/bin/google-chrome"

MOLDURA = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;background:linear-gradient(160deg,#eef1f5,#dfe5ec);}}
.cel{{width:382px;margin:30px auto;padding:14px;border-radius:56px;background:#0f1115;
box-shadow:0 30px 60px -20px rgba(15,17,21,.55)}}
.tela{{border-radius:44px;overflow:hidden;line-height:0}}
.tela img{{width:382px;display:block}}
</style></head><body><div class="cel"><div class="tela"><img src="data:image/png;base64,{b64}"></div></div></body></html>"""


def tirar(slug, pw):
    html = RAIZ / f"{slug}.html"
    if not html.exists():
        raise SystemExit(f"Prévia não encontrada: {html}")
    SAIDA.mkdir(parents=True, exist_ok=True)
    nav = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    pag = nav.new_page(viewport={"width": 382, "height": 800}, device_scale_factor=2)
    pag.route("**/*", lambda r: r.abort() if not r.request.url.startswith("file:") else r.continue_())
    pag.goto(html.as_uri())
    pag.wait_for_timeout(300)
    tela = pag.screenshot(clip={"x": 0, "y": 0, "width": 382, "height": 800})
    pag2 = nav.new_page(viewport={"width": 470, "height": 888}, device_scale_factor=2)
    pag2.set_content(MOLDURA.format(b64=base64.b64encode(tela).decode()))
    destino = SAIDA / f"{slug}.png"
    pag2.screenshot(path=str(destino), full_page=True)
    nav.close()
    return destino


if __name__ == "__main__":
    with sync_playwright() as pw:
        for s in sys.argv[1:]:
            print(tirar(s, pw))
