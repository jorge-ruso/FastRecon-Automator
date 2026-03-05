#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║           RECON AUTOMATOR - OSINT Reconnaissance Tool        ║
║           Autor: Pentest Toolkit | Uso: Autorizado únicamente║
╚══════════════════════════════════════════════════════════════╝

Automatiza la fase de reconocimiento de un pentest:
  - Enumeración de subdominios (subfinder, assetfinder, amass)
  - Resolución DNS y detección de IPs activas
  - Escaneo de puertos con nmap
  - Detección de tecnologías web (whatweb)
  - Verificación de servicios HTTP/HTTPS (httpx)
  - Generación de reporte HTML interactivo

Uso:
  python3 recon_automator.py -d example.com
  python3 recon_automator.py -d example.com --full --output /tmp/recon
  python3 recon_automator.py -d example.com --nmap-args "-sV -sC -p 80,443,8080"
"""

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path


# ─── Colores ANSI ────────────────────────────────────────────────────────────
class C:
    RED    = "\033[91m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    BLUE   = "\033[94m"
    CYAN   = "\033[96m"
    BOLD   = "\033[1m"
    DIM    = "\033[2m"
    RESET  = "\033[0m"

def banner():
    print(f"""{C.CYAN}{C.BOLD}
  ██████╗ ███████╗ ██████╗ ██████╗ ███╗   ██╗
  ██╔══██╗██╔════╝██╔════╝██╔═══██╗████╗  ██║
  ██████╔╝█████╗  ██║     ██║   ██║██╔██╗ ██║
  ██╔══██╗██╔══╝  ██║     ██║   ██║██║╚██╗██║
  ██║  ██║███████╗╚██████╗╚██████╔╝██║ ╚████║
  ╚═╝  ╚═╝╚══════╝ ╚═════╝ ╚═════╝ ╚═╝  ╚═══╝
  {C.RESET}{C.DIM}  OSINT Reconnaissance Automator v2.0{C.RESET}
  {C.YELLOW}  ⚠  Solo para uso en sistemas autorizados{C.RESET}
    """)

def log(level, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    icons = {"info": f"{C.BLUE}[*]{C.RESET}", "ok": f"{C.GREEN}[✓]{C.RESET}",
             "warn": f"{C.YELLOW}[!]{C.RESET}", "err": f"{C.RED}[✗]{C.RESET}",
             "run": f"{C.CYAN}[>]{C.RESET}"}
    print(f"  {C.DIM}{ts}{C.RESET} {icons.get(level,'[?]')} {msg}")

def check_tool(name):
    return shutil.which(name) is not None

# ─── Estructura de directorios ────────────────────────────────────────────────
def setup_workspace(domain: str, base_dir: str) -> dict:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    root = Path(base_dir) / f"{domain}_{ts}"
    dirs = {
        "root":       root,
        "subdomains": root / "01_subdomains",
        "dns":        root / "02_dns",
        "ports":      root / "03_ports",
        "web":        root / "04_web",
        "screenshots":root / "05_screenshots",
        "reports":    root / "06_reports",
        "raw":        root / "raw_output",
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    log("ok", f"Workspace creado: {C.BOLD}{root}{C.RESET}")
    return dirs

# ─── Runner de comandos ───────────────────────────────────────────────────────
def run_cmd(cmd: str, outfile: Path = None, timeout: int = 300) -> tuple[int, str]:
    """Ejecuta un comando shell y opcionalmente guarda la salida."""
    log("run", f"{C.DIM}{cmd}{C.RESET}")
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        output = result.stdout + result.stderr
        if outfile:
            outfile.write_text(output, encoding="utf-8")
        return result.returncode, result.stdout.strip()
    except subprocess.TimeoutExpired:
        log("warn", f"Timeout ({timeout}s) en: {cmd[:60]}...")
        return -1, ""
    except Exception as e:
        log("err", f"Error ejecutando comando: {e}")
        return -1, ""

# ─── FASE 1: Enumeración de subdominios ──────────────────────────────────────
def phase_subdomains(domain: str, dirs: dict, full: bool) -> set:
    log("info", f"{C.BOLD}FASE 1:{C.RESET} Enumeración de subdominios")
    subdomains = set()
    tools_results = []

    # subfinder
    if check_tool("subfinder"):
        out = dirs["subdomains"] / "subfinder.txt"
        rc, stdout = run_cmd(f"subfinder -d {domain} -silent -o {out}", timeout=120)
        if rc == 0 and out.exists():
            found = set(out.read_text().splitlines())
            subdomains |= found
            tools_results.append(("subfinder", len(found)))
            log("ok", f"subfinder → {C.GREEN}{len(found)} subdominios{C.RESET}")
    else:
        log("warn", "subfinder no instalado — omitiendo")

    # assetfinder
    if check_tool("assetfinder"):
        out = dirs["subdomains"] / "assetfinder.txt"
        rc, stdout = run_cmd(f"assetfinder --subs-only {domain} > {out}", timeout=120)
        if out.exists():
            found = set(l for l in out.read_text().splitlines() if domain in l)
            subdomains |= found
            tools_results.append(("assetfinder", len(found)))
            log("ok", f"assetfinder → {C.GREEN}{len(found)} subdominios{C.RESET}")
    else:
        log("warn", "assetfinder no instalado — omitiendo")

    # amass (solo en modo --full, es lento)
    if full and check_tool("amass"):
        out = dirs["subdomains"] / "amass.txt"
        log("info", "amass en modo pasivo (puede tardar ~3 min)...")
        rc, stdout = run_cmd(f"amass enum -passive -d {domain} -o {out}", timeout=300)
        if out.exists():
            found = set(out.read_text().splitlines())
            subdomains |= found
            tools_results.append(("amass", len(found)))
            log("ok", f"amass → {C.GREEN}{len(found)} subdominios{C.RESET}")
    elif full:
        log("warn", "amass no instalado — omitiendo (modo full)")

    # Fallback: DNS brute básico con wordlist del sistema si no hay herramientas
    if not subdomains:
        log("warn", "Sin herramientas OSINT. Usando resolución DNS básica...")
        common = ["www","mail","ftp","api","dev","staging","admin","test","vpn",
                  "remote","portal","app","static","cdn","m","blog","shop"]
        for sub in common:
            fqdn = f"{sub}.{domain}"
            try:
                socket.gethostbyname(fqdn)
                subdomains.add(fqdn)
            except socket.gaierror:
                pass
        tools_results.append(("dns_brute", len(subdomains)))
        log("ok", f"DNS brute básico → {C.GREEN}{len(subdomains)} subdominios{C.RESET}")

    # Guardar lista consolidada y deduplicada
    all_subs = sorted(subdomains)
    consolidated = dirs["subdomains"] / "all_subdomains.txt"
    consolidated.write_text("\n".join(all_subs), encoding="utf-8")
    log("ok", f"Total único: {C.BOLD}{C.GREEN}{len(all_subs)}{C.RESET} subdominios → {consolidated.name}")

    return subdomains, tools_results

# ─── FASE 2: Resolución DNS ───────────────────────────────────────────────────
def phase_dns(domain: str, subdomains: set, dirs: dict) -> dict:
    log("info", f"{C.BOLD}FASE 2:{C.RESET} Resolución DNS y detección de IPs")
    dns_data = {}

    def resolve(sub):
        try:
            ip = socket.gethostbyname(sub)
            return sub, ip
        except socket.gaierror:
            return sub, None

    resolved = 0
    with ThreadPoolExecutor(max_workers=50) as ex:
        futures = {ex.submit(resolve, s): s for s in subdomains}
        for future in as_completed(futures):
            sub, ip = future.result()
            if ip:
                dns_data[sub] = ip
                resolved += 1

    # Guardar resultados
    dns_file = dirs["dns"] / "resolved.txt"
    lines = [f"{sub:<50} {ip}" for sub, ip in sorted(dns_data.items())]
    dns_file.write_text("\n".join(lines), encoding="utf-8")

    # IPs únicas
    unique_ips = sorted(set(dns_data.values()))
    ips_file = dirs["dns"] / "unique_ips.txt"
    ips_file.write_text("\n".join(unique_ips), encoding="utf-8")

    log("ok", f"Resueltos: {C.GREEN}{resolved}/{len(subdomains)}{C.RESET} → {len(unique_ips)} IPs únicas")
    return dns_data, unique_ips

# ─── FASE 3: Escaneo de puertos con Nmap ─────────────────────────────────────
def phase_nmap(domain: str, unique_ips: list, dirs: dict, nmap_args: str) -> dict:
    log("info", f"{C.BOLD}FASE 3:{C.RESET} Escaneo de puertos (nmap)")
    nmap_results = {}

    if not check_tool("nmap"):
        log("err", "nmap no encontrado. Instala: sudo apt install nmap")
        return nmap_results

    if not unique_ips:
        log("warn", "Sin IPs para escanear")
        return nmap_results

    # Escaneo del dominio principal
    targets = [domain] + unique_ips[:10]  # limitar IPs para no tardar mucho

    for target in targets:
        safe_name = re.sub(r'[^a-zA-Z0-9._-]', '_', target)
        out_xml  = dirs["ports"] / f"{safe_name}.xml"
        out_txt  = dirs["ports"] / f"{safe_name}.txt"

        cmd = f"nmap {nmap_args} -oX {out_xml} -oN {out_txt} {target}"
        rc, _ = run_cmd(cmd, timeout=240)

        if rc == 0 and out_txt.exists():
            content = out_txt.read_text()
            # Parsear puertos abiertos del texto nmap
            open_ports = re.findall(r'(\d+)/tcp\s+open\s+(\S+)', content)
            nmap_results[target] = {
                "ports": open_ports,
                "raw": content,
                "file": str(out_txt)
            }
            if open_ports:
                ports_str = ", ".join([f"{p}/{s}" for p, s in open_ports[:8]])
                log("ok", f"{C.BOLD}{target}{C.RESET} → {C.GREEN}{ports_str}{C.RESET}")
            else:
                log("warn", f"{target} → sin puertos abiertos detectados")

    return nmap_results

# ─── FASE 4: Fingerprinting Web ──────────────────────────────────────────────
def phase_web(subdomains: set, dirs: dict) -> dict:
    log("info", f"{C.BOLD}FASE 4:{C.RESET} Fingerprinting web")
    web_data = {}

    # httpx para verificar servicios HTTP activos
    if check_tool("httpx"):
        subs_file = dirs["subdomains"] / "all_subdomains.txt"
        out = dirs["web"] / "httpx_results.txt"
        cmd = f"httpx -l {subs_file} -status-code -title -tech-detect -silent -o {out}"
        run_cmd(cmd, timeout=180)
        if out.exists():
            log("ok", f"httpx → {out.read_text().count(chr(10))} hosts web activos")
            for line in out.read_text().splitlines():
                parts = line.split()
                if parts:
                    web_data[parts[0]] = line
    else:
        log("warn", "httpx no instalado — verificación HTTP básica")
        # Fallback manual
        def check_http(sub):
            for scheme in ["https", "http"]:
                try:
                    import urllib.request
                    url = f"{scheme}://{sub}"
                    req = urllib.request.urlopen(url, timeout=5)
                    return sub, scheme, req.status
                except:
                    pass
            return sub, None, None

        with ThreadPoolExecutor(max_workers=20) as ex:
            futures = {ex.submit(check_http, s): s for s in list(subdomains)[:50]}
            for f in as_completed(futures):
                sub, scheme, status = f.result()
                if scheme:
                    web_data[sub] = f"{scheme}://{sub} [{status}]"

        out = dirs["web"] / "http_alive.txt"
        out.write_text("\n".join(web_data.values()), encoding="utf-8")
        log("ok", f"HTTP check → {C.GREEN}{len(web_data)} hosts activos{C.RESET}")

    # whatweb para tecnologías
    if check_tool("whatweb"):
        for sub in list(subdomains)[:20]:
            out = dirs["web"] / f"whatweb_{re.sub(r'[^a-z0-9]','_',sub)}.txt"
            run_cmd(f"whatweb -q {sub} > {out} 2>&1", timeout=30)

    return web_data

# ─── FASE 5: Generación de Reporte HTML ──────────────────────────────────────
def generate_report(domain: str, dirs: dict, results: dict) -> Path:
    log("info", f"{C.BOLD}FASE 5:{C.RESET} Generando reporte HTML")

    subdomains   = results.get("subdomains", set())
    dns_data     = results.get("dns_data", {})
    unique_ips   = results.get("unique_ips", [])
    nmap_results = results.get("nmap_results", {})
    web_data     = results.get("web_data", {})
    tools_used   = results.get("tools_used", [])
    duration     = results.get("duration", 0)

    # Construir filas de subdominios
    sub_rows = ""
    for sub in sorted(subdomains):
        ip = dns_data.get(sub, "—")
        has_web = "✓" if sub in web_data else "—"
        ip_badge = f'<span class="badge badge-ip">{ip}</span>' if ip != "—" else '<span class="badge badge-none">—</span>'
        web_badge = f'<span class="badge badge-ok">HTTP</span>' if has_web == "✓" else '<span class="badge badge-none">—</span>'
        sub_rows += f"""
        <tr>
            <td><code>{sub}</code></td>
            <td>{ip_badge}</td>
            <td>{web_badge}</td>
        </tr>"""

    # Construir cards de puertos
    nmap_cards = ""
    for target, data in nmap_results.items():
        ports = data.get("ports", [])
        if not ports:
            continue
        port_badges = "".join(
            f'<span class="port-badge port-{"danger" if p in ["22","3389","23","21"] else "warn" if p in ["80","8080","8443"] else "ok"}">{p}/{s}</span>'
            for p, s in ports
        )
        nmap_cards += f"""
        <div class="nmap-card">
            <div class="nmap-target">🎯 {target}</div>
            <div class="nmap-ports">{port_badges}</div>
        </div>"""

    # Tools usadas
    tools_html = "".join(
        f'<div class="tool-chip">{"✓" if avail else "✗"} {name} <span class="tool-count">{count}</span></div>'
        for name, count, avail in tools_used
    )

    # Reporte en texto plano también
    txt_report = dirs["reports"] / "recon_report.txt"
    txt_lines = [
        f"RECON REPORT — {domain}",
        f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Duración: {duration:.1f}s",
        "=" * 60,
        f"\nSUBDOMINIOS ({len(subdomains)} encontrados)",
        "-" * 40,
    ] + sorted(subdomains) + [
        f"\nIPs ÚNICAS ({len(unique_ips)})",
        "-" * 40,
    ] + unique_ips + [
        "\nPUERTOS ABIERTOS",
        "-" * 40,
    ] + [
        f"{t}: {', '.join(p+'/'+s for p,s in d['ports'])}"
        for t, d in nmap_results.items() if d.get("ports")
    ]
    txt_report.write_text("\n".join(txt_lines), encoding="utf-8")

    # HTML
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Recon Report — {domain}</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Syne:wght@400;700;800&display=swap');

  :root {{
    --bg:       #0a0c10;
    --bg2:      #111318;
    --bg3:      #181c24;
    --border:   #1e2530;
    --accent:   #00d4aa;
    --accent2:  #ff6b35;
    --accent3:  #7c6ff7;
    --text:     #c9d1d9;
    --muted:    #58647a;
    --red:      #ff4757;
    --green:    #00d4aa;
    --yellow:   #ffd32a;
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    background: var(--bg);
    color: var(--text);
    font-family: 'Syne', sans-serif;
    min-height: 100vh;
    padding: 0;
  }}

  /* Header */
  .header {{
    background: linear-gradient(135deg, #0d1117 0%, #161b22 50%, #0d1117 100%);
    border-bottom: 1px solid var(--border);
    padding: 40px 60px;
    position: relative;
    overflow: hidden;
  }}
  .header::before {{
    content: '';
    position: absolute;
    top: -50%;
    left: -10%;
    width: 400px;
    height: 400px;
    background: radial-gradient(circle, rgba(0,212,170,0.06) 0%, transparent 70%);
    pointer-events: none;
  }}
  .header::after {{
    content: '';
    position: absolute;
    top: 0; right: 0; bottom: 0;
    width: 3px;
    background: linear-gradient(to bottom, transparent, var(--accent), transparent);
  }}
  .header-label {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    color: var(--accent);
    letter-spacing: 3px;
    text-transform: uppercase;
    margin-bottom: 12px;
    opacity: 0.8;
  }}
  .header h1 {{
    font-size: 42px;
    font-weight: 800;
    color: #fff;
    letter-spacing: -1px;
    line-height: 1;
  }}
  .header h1 span {{ color: var(--accent); }}
  .header-meta {{
    margin-top: 16px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    color: var(--muted);
    display: flex;
    gap: 24px;
    flex-wrap: wrap;
  }}
  .header-meta span {{ color: var(--text); }}

  /* Layout */
  .container {{ padding: 40px 60px; max-width: 1400px; }}

  /* Stats bar */
  .stats-bar {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 16px;
    margin-bottom: 40px;
  }}
  .stat-card {{
    background: var(--bg2);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px 24px;
    position: relative;
    overflow: hidden;
    transition: border-color 0.2s;
  }}
  .stat-card:hover {{ border-color: var(--accent); }}
  .stat-card::before {{
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: var(--accent-color, var(--accent));
  }}
  .stat-num {{
    font-size: 36px;
    font-weight: 800;
    color: #fff;
    line-height: 1;
    font-family: 'JetBrains Mono', monospace;
  }}
  .stat-label {{
    font-size: 11px;
    color: var(--muted);
    letter-spacing: 1px;
    text-transform: uppercase;
    margin-top: 6px;
  }}

  /* Section */
  .section {{
    margin-bottom: 40px;
  }}
  .section-header {{
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 20px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--border);
  }}
  .section-icon {{
    width: 32px; height: 32px;
    background: var(--bg3);
    border: 1px solid var(--border);
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    font-size: 14px;
  }}
  .section-title {{
    font-size: 16px;
    font-weight: 700;
    color: #fff;
    letter-spacing: 0.5px;
  }}
  .section-count {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    color: var(--accent);
    background: rgba(0,212,170,0.1);
    padding: 2px 8px;
    border-radius: 20px;
    margin-left: auto;
  }}

  /* Table */
  .table-wrapper {{
    background: var(--bg2);
    border: 1px solid var(--border);
    border-radius: 12px;
    overflow: hidden;
  }}
  table {{ width: 100%; border-collapse: collapse; }}
  thead th {{
    background: var(--bg3);
    padding: 12px 20px;
    text-align: left;
    font-size: 11px;
    font-weight: 700;
    color: var(--muted);
    letter-spacing: 1.5px;
    text-transform: uppercase;
    border-bottom: 1px solid var(--border);
  }}
  tbody tr {{
    border-bottom: 1px solid var(--border);
    transition: background 0.15s;
  }}
  tbody tr:last-child {{ border-bottom: none; }}
  tbody tr:hover {{ background: rgba(255,255,255,0.02); }}
  tbody td {{
    padding: 12px 20px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    color: var(--text);
    vertical-align: middle;
  }}

  /* Badges */
  .badge {{
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 700;
  }}
  .badge-ip   {{ background: rgba(124,111,247,0.15); color: var(--accent3); border: 1px solid rgba(124,111,247,0.3); }}
  .badge-ok   {{ background: rgba(0,212,170,0.12); color: var(--green); border: 1px solid rgba(0,212,170,0.3); }}
  .badge-none {{ background: rgba(88,100,122,0.15); color: var(--muted); }}

  /* Nmap cards */
  .nmap-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 16px; }}
  .nmap-card {{
    background: var(--bg2);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
    transition: border-color 0.2s;
  }}
  .nmap-card:hover {{ border-color: var(--accent2); }}
  .nmap-target {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    color: #fff;
    font-weight: 700;
    margin-bottom: 12px;
    padding-bottom: 10px;
    border-bottom: 1px solid var(--border);
  }}
  .nmap-ports {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .port-badge {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    font-weight: 700;
    padding: 4px 10px;
    border-radius: 6px;
  }}
  .port-ok     {{ background: rgba(0,212,170,0.12); color: var(--green); border: 1px solid rgba(0,212,170,0.25); }}
  .port-warn   {{ background: rgba(255,211,42,0.1); color: var(--yellow); border: 1px solid rgba(255,211,42,0.25); }}
  .port-danger {{ background: rgba(255,71,87,0.1); color: var(--red); border: 1px solid rgba(255,71,87,0.25); }}

  /* Tools */
  .tools-row {{ display: flex; flex-wrap: wrap; gap: 10px; }}
  .tool-chip {{
    background: var(--bg3);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 13px;
    font-family: 'JetBrains Mono', monospace;
    color: var(--text);
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .tool-count {{
    background: rgba(0,212,170,0.12);
    color: var(--accent);
    border-radius: 12px;
    padding: 1px 8px;
    font-size: 11px;
  }}

  /* IPs */
  .ip-grid {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .ip-chip {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    background: var(--bg2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 12px;
    color: var(--accent3);
    transition: border-color 0.2s;
  }}
  .ip-chip:hover {{ border-color: var(--accent3); }}

  /* Search */
  .search-box {{
    width: 100%;
    background: var(--bg2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 16px;
    color: var(--text);
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    margin-bottom: 12px;
    outline: none;
    transition: border-color 0.2s;
  }}
  .search-box:focus {{ border-color: var(--accent); }}

  /* Footer */
  .footer {{
    margin-top: 60px;
    padding: 24px 60px;
    border-top: 1px solid var(--border);
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    color: var(--muted);
    display: flex;
    justify-content: space-between;
  }}
  .warning-badge {{
    background: rgba(255,107,53,0.1);
    border: 1px solid rgba(255,107,53,0.3);
    color: var(--accent2);
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 11px;
  }}
</style>
</head>
<body>

<div class="header">
  <div class="header-label">// recon report</div>
  <h1>Recon <span>{domain}</span></h1>
  <div class="header-meta">
    <span>📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</span>
    <span>⏱ {duration:.1f}s duración</span>
    <span>🔍 Reconocimiento pasivo/activo</span>
    <span class="warning-badge">⚠ Solo uso autorizado</span>
  </div>
</div>

<div class="container">

  <!-- Stats -->
  <div class="stats-bar">
    <div class="stat-card" style="--accent-color: var(--accent)">
      <div class="stat-num">{len(subdomains)}</div>
      <div class="stat-label">Subdominios</div>
    </div>
    <div class="stat-card" style="--accent-color: var(--accent3)">
      <div class="stat-num">{len(dns_data)}</div>
      <div class="stat-label">DNS Resueltos</div>
    </div>
    <div class="stat-card" style="--accent-color: #ffd32a">
      <div class="stat-num">{len(unique_ips)}</div>
      <div class="stat-label">IPs Únicas</div>
    </div>
    <div class="stat-card" style="--accent-color: var(--accent2)">
      <div class="stat-num">{sum(len(d.get('ports',[])) for d in nmap_results.values())}</div>
      <div class="stat-label">Puertos Abiertos</div>
    </div>
    <div class="stat-card" style="--accent-color: var(--green)">
      <div class="stat-num">{len(web_data)}</div>
      <div class="stat-label">Hosts Web</div>
    </div>
    <div class="stat-card" style="--accent-color: var(--muted)">
      <div class="stat-num">{len(nmap_results)}</div>
      <div class="stat-label">Targets Nmap</div>
    </div>
  </div>

  <!-- Tools usadas -->
  <div class="section">
    <div class="section-header">
      <div class="section-icon">🛠</div>
      <div class="section-title">Herramientas utilizadas</div>
    </div>
    <div class="tools-row">{tools_html or '<span style="color:var(--muted);font-size:13px">Sin herramientas externas detectadas</span>'}</div>
  </div>

  <!-- IPs únicas -->
  {"" if not unique_ips else f'''
  <div class="section">
    <div class="section-header">
      <div class="section-icon">🌐</div>
      <div class="section-title">IPs Únicas</div>
      <div class="section-count">{len(unique_ips)}</div>
    </div>
    <div class="ip-grid">{"".join(f'<div class="ip-chip">{ip}</div>' for ip in unique_ips)}</div>
  </div>
  '''}

  <!-- Subdominios -->
  <div class="section">
    <div class="section-header">
      <div class="section-icon">🔎</div>
      <div class="section-title">Subdominios descubiertos</div>
      <div class="section-count">{len(subdomains)}</div>
    </div>
    <input type="text" class="search-box" id="subSearch" placeholder="Filtrar subdominios..." oninput="filterTable(this,'subTable')">
    <div class="table-wrapper">
      <table id="subTable">
        <thead><tr><th>Subdominio</th><th>IP Resuelta</th><th>Web</th></tr></thead>
        <tbody>{sub_rows or '<tr><td colspan="3" style="text-align:center;color:var(--muted);padding:30px">Sin subdominios encontrados</td></tr>'}</tbody>
      </table>
    </div>
  </div>

  <!-- Nmap -->
  <div class="section">
    <div class="section-header">
      <div class="section-icon">📡</div>
      <div class="section-title">Resultados Nmap</div>
      <div class="section-count">{len(nmap_results)}</div>
    </div>
    <div class="nmap-grid">{nmap_cards or '<div style="color:var(--muted);font-size:13px;padding:20px">Sin resultados de nmap (herramienta no disponible o sin puertos abiertos)</div>'}</div>
  </div>

</div>

<div class="footer">
  <span>recon_automator v2.0 · {domain} · {datetime.now().strftime('%Y-%m-%d')}</span>
  <span>⚠ Este reporte contiene información sensible — mantenlo seguro</span>
</div>

<script>
function filterTable(input, tableId) {{
  const filter = input.value.toLowerCase();
  const rows = document.querySelectorAll(`#${{tableId}} tbody tr`);
  rows.forEach(row => {{
    row.style.display = row.textContent.toLowerCase().includes(filter) ? '' : 'none';
  }});
}}
</script>
</body>
</html>"""

    report_path = dirs["reports"] / "recon_report.html"
    report_path.write_text(html, encoding="utf-8")
    log("ok", f"Reporte HTML → {C.BOLD}{report_path}{C.RESET}")
    log("ok", f"Reporte TXT  → {C.BOLD}{txt_report}{C.RESET}")
    return report_path

# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    banner()

    parser = argparse.ArgumentParser(
        description="OSINT Recon Automator — Automatiza la fase de reconocimiento",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("-d", "--domain",     required=True,  help="Dominio objetivo (ej: example.com)")
    parser.add_argument("-o", "--output",     default="./recon_results", help="Directorio de salida")
    parser.add_argument("--full",             action="store_true", help="Modo completo (incluye amass, más lento)")
    parser.add_argument("--nmap-args",        default="-sV --top-ports 1000 -T4 --open",
                                              help="Argumentos para nmap")
    parser.add_argument("--skip-nmap",        action="store_true", help="Omitir escaneo nmap")
    parser.add_argument("--skip-web",         action="store_true", help="Omitir fingerprinting web")
    parser.add_argument("--threads",          type=int, default=50, help="Hilos para DNS resolution")
    args = parser.parse_args()

    # Validar dominio básico
    if not re.match(r'^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', args.domain):
        log("err", f"Dominio inválido: {args.domain}")
        sys.exit(1)

    print(f"\n  {C.BOLD}Target:{C.RESET} {C.CYAN}{args.domain}{C.RESET}")
    print(f"  {C.BOLD}Modo:{C.RESET}   {'Full (amass incluido)' if args.full else 'Estándar'}")
    print(f"  {C.BOLD}Output:{C.RESET} {args.output}\n")

    start = time.time()
    dirs  = setup_workspace(args.domain, args.output)
    tools_used = []

    # Fase 1: Subdominios
    subdomains, sub_tools = phase_subdomains(args.domain, dirs, args.full)
    for name, count in sub_tools:
        avail = check_tool(name) or name == "dns_brute"
        tools_used.append((name, count, avail))

    # Fase 2: DNS
    dns_data, unique_ips = phase_dns(args.domain, subdomains, dirs)

    # Fase 3: Nmap
    nmap_results = {}
    if not args.skip_nmap:
        nmap_results = phase_nmap(args.domain, unique_ips, dirs, args.nmap_args)
        if check_tool("nmap"):
            tools_used.append(("nmap", len(nmap_results), True))

    # Fase 4: Web
    web_data = {}
    if not args.skip_web:
        web_data = phase_web(subdomains, dirs)
        if check_tool("httpx"):
            tools_used.append(("httpx", len(web_data), True))

    # Fase 5: Reporte
    duration = time.time() - start
    report_path = generate_report(
        domain=args.domain,
        dirs=dirs,
        results={
            "subdomains": subdomains,
            "dns_data": dns_data,
            "unique_ips": unique_ips,
            "nmap_results": nmap_results,
            "web_data": web_data,
            "tools_used": tools_used,
            "duration": duration,
        }
    )

    # Guardar metadata JSON
    meta = {
        "domain": args.domain,
        "timestamp": datetime.now().isoformat(),
        "duration_seconds": round(duration, 2),
        "stats": {
            "subdomains": len(subdomains),
            "dns_resolved": len(dns_data),
            "unique_ips": len(unique_ips),
            "open_ports": sum(len(d.get("ports",[])) for d in nmap_results.values()),
            "web_hosts": len(web_data),
        }
    }
    (dirs["reports"] / "metadata.json").write_text(json.dumps(meta, indent=2))

    # Resumen final
    print(f"""
  {C.BOLD}{'─'*50}{C.RESET}
  {C.GREEN}{C.BOLD}✓ Reconocimiento completado{C.RESET} en {C.YELLOW}{duration:.1f}s{C.RESET}

  {C.BOLD}Resumen:{C.RESET}
    • Subdominios encontrados : {C.GREEN}{len(subdomains)}{C.RESET}
    • DNS resueltos           : {C.GREEN}{len(dns_data)}{C.RESET}
    • IPs únicas              : {C.GREEN}{len(unique_ips)}{C.RESET}
    • Puertos abiertos        : {C.GREEN}{sum(len(d.get('ports',[])) for d in nmap_results.values())}{C.RESET}
    • Hosts web activos       : {C.GREEN}{len(web_data)}{C.RESET}

  {C.BOLD}Reportes:{C.RESET}
    📄 HTML : {C.CYAN}{report_path}{C.RESET}
    📝 TXT  : {C.CYAN}{dirs['reports'] / 'recon_report.txt'}{C.RESET}
    📂 Data : {C.CYAN}{dirs['root']}{C.RESET}
  {C.BOLD}{'─'*50}{C.RESET}
    """)

if __name__ == "__main__":
    main()
