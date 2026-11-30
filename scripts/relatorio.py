"""Gera relatorio.pdf a partir dos arquivos reais em evidencias/."""
import base64
import html
import re
from itertools import count
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
EV = RAIZ / "evidencias"
numero_figura = count(1)


def img(nome, legenda):
    dados = base64.b64encode((EV / nome).read_bytes()).decode()
    # ABNT: identificação acima da figura e fonte abaixo.
    return (f"<figure><figcaption>Figura {next(numero_figura)}: {legenda}</figcaption>"
            f'<img src="data:image/png;base64,{dados}">'
            '<div class="fonte">Fonte: Autoria própria (2026).</div></figure>')


def term(nome, ultimas=None, filtro=None):
    texto = (EV / nome).read_text(encoding="utf-8", errors="replace")
    linhas = [re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", l).rstrip() for l in texto.splitlines()]
    nota = ""
    if filtro:
        linhas, nota = [l for l in linhas if re.search(filtro, l)], " (linhas filtradas)"
    if ultimas and len(linhas) > ultimas:
        linhas, nota = linhas[-ultimas:], f" (últimas {ultimas} linhas)"
    return (f'<div class="t">Saída de terminal: evidencias/{nome}{nota}</div>'
            f"<pre>{html.escape(chr(10).join(linhas).strip())}</pre>")


CSS = """
@page{size:A4;margin:20mm 18mm}
body{font:11pt/1.5 Arial,sans-serif;color:#000}
h1{font-size:20pt;font-weight:normal;margin:0}h2{font-size:15pt;font-weight:normal;margin:20px 0 6px;break-after:avoid}
h3{font-size:12pt;font-weight:bold;margin:12px 0 4px;break-after:avoid}
figure{margin:14px 0;break-inside:avoid;text-align:center}img{width:100%}
figcaption,.fonte{font-size:10pt}figcaption{margin-bottom:4px}
.t{font-size:10pt;margin-top:8px;break-after:avoid}
pre{border:1px solid #000;padding:6px;font:6pt/1.35 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;margin:2px 0 10px}
table{border-collapse:collapse;width:100%;font-size:10pt}td,th{border:1px solid #000;padding:5px 7px;text-align:left;vertical-align:top}
tr{break-inside:avoid}code{font-family:Arial,sans-serif;font-size:inherit}
"""

CORPO = f"""
<h1>Atividade 02: Airflow Distribuído</h1>
<p>Orquestração de Workflows · Calango Investimentos<br>Victor Fernandes Magalhães</p>

<h2>1. Solução</h2>
<p>A DAG <code>fakestore_pipeline</code> captura Users, Products e Carts da FakeStore API em três tasks
paralelas e grava em um PostgreSQL próprio (<code>marketplace</code>). A task <code>consolidar</code> confere
a integridade e calcula o total de vendas.</p>
<table><tr><th>Requisito</th><th>Implementação</th></tr>
<tr><td>TaskFlow</td><td><code>consolidar(capturar_users(), capturar_products(), capturar_carts())</code>: as dependências saem das chamadas.</td></tr>
<tr><td>XCom pequeno</td><td>As capturas retornam só a contagem e o nome do worker; os dados vão direto para o banco.</td></tr>
<tr><td>Agendamento</td><td>Diário às 6h; <code>start_date</code> com pendulum em America/Sao_Paulo e <code>catchup=False</code>.</td></tr>
<tr><td>Reexecução segura</td><td>Upsert por id em ordem fixa, o que evita duplicidade e deadlock entre execuções simultâneas.</td></tr>
<tr><td>Privacidade</td><td>O campo de senha devolvido pela API não é gravado.</td></tr></table>
<p>As DAGs fazem parte da imagem, então todo worker novo usa o mesmo código. Os logs ficam em um volume
compartilhado e continuam disponíveis depois que um worker é removido. Cada worker executa até 2 tasks.</p>

<h2>2. Carregamento dos serviços em grupos</h2>
<h3>2.1 Bancos e Redis</h3>{term('01_infra.txt')}
<h3>2.2 Inicialização do Airflow</h3>{term('02_init.txt', ultimas=6)}
<h3>2.3 Webserver, scheduler e Flower</h3>{term('03_airflow.txt', ultimas=12)}
<h3>2.4 Três workers fixos</h3>{term('04_workers3.txt')}

<h2>3. Execução com 3 workers fixos</h2>
<p>As três capturas começaram no mesmo segundo, cada uma em um worker (coluna <code>worker</code>).</p>
{img('flower_3.png', 'Flower com 3 workers online')}
{img('graph_fixo.png', 'Graph da execução fixo_3_workers')}
{term('05_execucao_fixa.txt')}

<h2>4. Parada e destruição dos workers</h2>{term('06_destruir.txt')}

<h2>5. Quantidade dinâmica de workers</h2>
<p>Os três serviços fixos deram lugar a um único serviço <code>airflow-worker</code>, sem nome, hostname ou
porta fixa, replicado com <code>--scale</code>. Nos prints desta seção, os workers <i>Offline</i> são os já
destruídos, que o Flower mantém no histórico.</p>
<h3>5.1 Cinco workers</h3>{term('07_scale5.txt', ultimas=38)}
{img('flower_5.png', 'Flower com 5 workers online')}
<h3>5.2 Redução para dois, sem derrubar os serviços</h3>
<p>O <code>StartedAt</code> dos bancos, Redis, scheduler, webserver e Flower é igual antes (5.1) e depois (5.2):
nenhum deles foi reiniciado. O <code>airflow-init</code>, que só prepara o banco e termina, foi executado de novo pelo Compose.</p>
{term('08_scale2.txt')}
{img('flower_2.png', 'Flower com 2 workers online')}

<h2>6. Escala automática (1 a 5 workers)</h2>
<h3>6.1 Abordagem escolhida</h3>
<p>Um serviço <code>autoscaler</code> em Python cria e remove containers de workers. Ele consulta a demanda,
espera 5 s e repete; com o tempo das consultas, cada ciclo leva cerca de 9 s.</p>
<table>
<tr><th>Informação usada</th><td>Tamanho da fila <code>default</code> no Redis + tasks ativas e reservadas informadas pelos workers
(<code>inspect</code> do Celery). Usar só a fila seria um erro: ela pode estar vazia com todos os workers ocupados.</td></tr>
<tr><th>Cálculo</th><td><code>desejado = teto(demanda / 2)</code>, limitado entre 1 e 5. Exemplo: 15 tasks / 2 = 7,5 → 8, limitado a 5.</td></tr>
<tr><th>Quando aumenta</th><td>No mesmo ciclo em que o desejado supera os workers em serviço. Vai direto ao valor necessário.</td></tr>
<tr><th>Quando diminui</th><td>Quando o desejado fica abaixo dos workers em serviço por 30 s seguidos. Remove um por vez, com nova espera entre remoções.
Se algum worker não responder, a redução é adiada. O worker menos ocupado é escolhido.</td></tr>
<tr><th>Sem perda de trabalho</th><td>(1) <code>cancel_consumer</code> impede que o worker receba tasks novas. (2) O autoscaler espera duas leituras
seguidas com zero tasks; falta de resposta não conta como zero. (3) Só então envia SIGTERM. Com <code>DUMB_INIT_SETSID=0</code>,
o Celery faz <i>warm shutdown</i>, com até 5 min de tolerância. Um worker em drenagem também conta para o teto de 5.</td></tr>
</table>

<h3>6.2 Alternativas consideradas</h3>
<table><tr><th>Alternativa</th><th>Por que não foi escolhida</th></tr>
<tr><td><code>celery worker --autoscale</code></td><td>Muda os processos dentro de um worker, não a quantidade de workers. Os containers continuariam ligados.</td></tr>
<tr><td>KEDA no Kubernetes</td><td>É a opção mais indicada para produção, mas exige um cluster Kubernetes, e o laboratório usa Docker Compose.</td></tr>
<tr><td>KubernetesExecutor</td><td>Cria um pod por task, mas substitui o CeleryExecutor exigido na atividade.</td></tr>
<tr><td>Escala por CPU</td><td>As capturas passam a maior parte do tempo esperando: a CPU fica baixa mesmo com fila grande.</td></tr>
<tr><td>Escala por horário (20h às 23h)</td><td>Não reage a picos fora do horário e gasta recursos se o pico não acontecer.</td></tr>
<tr><td><code>--scale</code> também para reduzir</td><td>O Compose escolhe qual container remover sem considerar as tasks em execução. Por isso, o autoscaler só o usa para aumentar.</td></tr></table>
<p><b>Limitações:</b> o autoscaler acessa o socket do Docker, o que equivale a controle total do host. Isso só é
aceitável neste laboratório; em produção, a recomendação é KEDA. Um worker novo leva cerca de 20 s para começar a
receber tasks. A drenagem protege contra a redução de workers, não contra uma queda abrupta da máquina.</p>

<h3>6.3 Início do autoscaler</h3>{term('09_autoscaler_up.txt')}
<h3>6.4 Pico: 5 execuções simultâneas</h3>
<p>Foram 5 execuções simultâneas, com 15 capturas de 40 s. O enunciado sugere 20 s; o tempo maior permitiu registrar
os 5 workers no Flower. O Flower foi reiniciado antes deste teste para limpar o histórico. Um pico anterior, com
capturas de 20 s (execuções <code>blackfriday_*</code>), também foi de 1 a 5 e voltou a 1, sem falhas.</p>
{term('10_disparo.txt')}
{img('flower_pico.png', 'Flower durante o pico: 5 workers online e 10 tasks ativas')}
<h3>6.5 Log completo do autoscaler: 1 → 5 → 1</h3>{term('11_autoscaler_pico.txt')}
{img('flower_pos_pico.png', 'Flower depois do pico: 1 worker online')}
<h3>6.6 Resultado: 20 tasks com sucesso na primeira tentativa</h3>
{img('graph_pico.png', 'Graph da execução pico_final_5, sem falhas')}
{term('12_tasks_pico.txt')}

<h2>7. Teste extra: redução com o worker ocupado</h2>
<p>No pico, os workers removidos já estavam vazios. Para testar a redução durante uma task, foi feito antes do
pico final um teste com 3 workers, iniciados manualmente, e uma captura de 100 s em cada um. O autoscaler escolheu
o <code>airflow-worker-2</code> (<code>7a1c05949c01</code>), que executava <code>capturar_products</code>. A task terminou com
sucesso, na primeira tentativa, às 09:51:06; o worker só foi removido às 09:51:29.</p>
{term('13_drenagem.txt')}
{img('graph_drenagem.png', 'Graph da execução drenagem_1, sem falhas')}

<h2>8. Conclusão</h2>
<p>Com todas as execuções somadas, as 72 tasks terminaram com sucesso, sem nova tentativa. O total inclui as
execuções agendadas e 5 execuções (<code>pico_1</code> a <code>pico_5</code>) de um primeiro teste descartado: nele, o
autoscaler ainda não funcionava por incompatibilidade entre as versões do kombu e do redis. As tasks terminaram,
mas os workers não escalaram. O problema foi corrigido fixando as mesmas versões usadas pelos workers.</p>
{term('14_todas_tasks.txt')}
<p>A capacidade acompanhou a demanda dentro do limite de 1 a 5 workers, sem manter os 5 ligados o dia todo.</p>
"""

with sync_playwright() as p:
    navegador = p.chromium.launch(channel="chrome")
    page = navegador.new_page()
    page.set_content(f'<html lang="pt-BR"><meta charset="utf-8"><title>Atividade 02</title>'
                     f"<style>{CSS}</style><body>{CORPO}</body></html>")
    page.pdf(path=str(RAIZ / "relatorio.pdf"), prefer_css_page_size=True, print_background=True,
             display_header_footer=True, header_template="<span></span>",
             footer_template='<div style="font-family:Arial;font-size:8px;width:100%;text-align:center">'
                             '<span class="pageNumber"></span>/<span class="totalPages"></span></div>')
    navegador.close()
