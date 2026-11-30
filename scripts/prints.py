"""Prints das UIs locais.

uso: python prints.py flower <saida.png>
     python prints.py graph <run_id> <saida.png>
     python prints.py grid <saida.png>
"""
import sys
from urllib.parse import quote

from playwright.sync_api import sync_playwright

AIRFLOW = "http://localhost:8080"
tipo, *args = sys.argv[1:]
saida = args[-1]

with sync_playwright() as p:
    navegador = p.chromium.launch(channel="chrome")
    page = navegador.new_page(viewport={"width": 1500, "height": 850})
    if tipo == "flower":
        page.goto("http://localhost:5555/workers")
        page.wait_for_timeout(4000)
    else:
        page.goto(f"{AIRFLOW}/login/")
        page.fill("#username", "airflow")
        page.fill("#password", "airflow")
        page.click("input[type=submit]")
        page.wait_for_url("**/home")
        destino = f"{AIRFLOW}/dags/fakestore_pipeline/grid"
        if tipo == "graph":
            destino += f"?dag_run_id={quote(args[0], safe='')}&tab=graph"
        page.goto(destino)
        page.wait_for_timeout(8000)
    page.screenshot(path=saida)
    navegador.close()
