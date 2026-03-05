# 🔍 FastRecon Automator

Automatizador de reconocimiento OSINT para pentesting.

## Herramientas
- subfinder, assetfinder, amass
- nmap, httpx, whatweb

## Instalación
`ash
./recon_setup.sh --install
`

## Uso
`ash
python3 recon_automator.py -d ejemplo.com
python3 recon_automator.py -d ejemplo.com --full
python3 recon_automator.py -d ejemplo.com --nmap-args "-sV -sC -p 80,443"
`

## Estructura de salida
`
target.com_20250115/
├── 01_subdomains/
├── 02_dns/
├── 03_ports/
├── 04_web/
└── 06_reports/  ← HTML + TXT + JSON
`

> ⚠️ Solo para uso en sistemas autorizados.
