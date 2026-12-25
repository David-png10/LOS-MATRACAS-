#!/usr/bin/env python3
"""Lee la API de Clash of Clans y genera sitio/index.html a partir de index.html (GitHub Actions)."""
import datetime, html, json, re, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

CLAN = "#2JLPJCVRL"
CARPETA = Path(__file__).resolve().parent
WEB = CARPETA / "index.html"
SALIDA = CARPETA / "sitio" / "index.html"
ROLES = [("Líder", "leader"), ("Colíderes", "coLeader"), ("Veteranos", "admin"), ("Miembros", "member")]


def api(ruta):
    token = os.environ.get("COC_TOKEN", "").strip()
    peticion = urllib.request.Request("https://cocproxy.royaleapi.dev/v1" + ruta,
                                      headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(peticion, timeout=30) as respuesta:
        return json.load(respuesta)


def js(datos):
    return json.dumps(datos, ensure_ascii=False).replace("<", "\\u003c")


def cambiar(patron, nuevo, texto):
    texto, n = re.subn(patron, lambda _: nuevo, texto, count=1, flags=re.S)
    if not n:
        sys.exit("No encuentro en la web la parte: " + patron)
    return texto


def main():
    clan = api("/clans/" + urllib.parse.quote(CLAN))
    miembros = clan["memberList"]
    fichas, extra = {}, {}
    for m in miembros:
        jugador = api("/players/" + urllib.parse.quote(m["tag"]))
        liga = (m.get("leagueTier") or m.get("league") or {}).get("name", "Sin liga")
        fichas[m["name"]] = [m.get("donations", 0), m.get("donationsReceived", 0), m.get("trophies", 0), liga]
        extra[m["name"]] = [m.get("expLevel", "?"), jugador.get("warStars", 0), liga, m["tag"].lstrip("#")]

    lista = f"<section><h2>La tropa: {len(miembros)} jugadores</h2>"
    for titulo, rol in ROLES:
        grupo = [m for m in miembros if m["role"] == rol]
        lista += f'<h3>{titulo} ({len(grupo)})</h3><ul class="tropa">'
        for m in grupo:
            th = m.get("townHallLevel", 0)
            lista += f'<li class="th{th}">{html.escape(m["name"])} · Ay. {th}</li>'
        lista += "</ul>"
    lista += "</section>"

    web = WEB.read_text(encoding="utf-8")
    web = cambiar(r"<section><h2>La tropa.*?</section>", lista, web)
    web = cambiar(r"const D=(\{\};`.*?a\.slice\(1\)\}\);|/\*D\*/.*?/\*fin\*/;)",
                  f"const D=/*D*/{js(fichas)}/*fin*/;", web)
    web = cambiar(r"const P=(\{'.*?\]\}|/\*P\*/.*?/\*fin\*/);", f"const P=/*P*/{js(extra)}/*fin*/;", web)
    web = cambiar(r"Datos del \d\d/\d\d/\d{4}", f"Datos del {datetime.date.today():%d/%m/%Y}", web)
    web = re.sub(r"\d+ de 50 plazas ocupadas", f"{len(miembros)} de 50 plazas ocupadas", web)

    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(web, encoding="utf-8")
    print(f"Web actualizada: {len(miembros)} jugadores.")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        if e.code == 403:
            sys.exit("La API rechaza la clave. Revisa el secreto COC_TOKEN y que la clave autorice la IP 45.79.218.79.")
        sys.exit(f"Error de la API: {e.code}")
    except (urllib.error.URLError, FileNotFoundError) as e:
        sys.exit(f"No se pudo actualizar: {e}")
