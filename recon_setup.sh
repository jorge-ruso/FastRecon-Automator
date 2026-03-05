#!/usr/bin/env bash
# ╔══════════════════════════════════════════════════════════╗
# ║  RECON AUTOMATOR — Setup & Quick Runner                  ║
# ║  Instala dependencias y lanza el reconocimiento          ║
# ╚══════════════════════════════════════════════════════════╝

set -euo pipefail

# ─── Colores ──────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; BOLD='\033[1m'; RESET='\033[0m'

info()  { echo -e "  ${CYAN}[*]${RESET} $*"; }
ok()    { echo -e "  ${GREEN}[✓]${RESET} $*"; }
warn()  { echo -e "  ${YELLOW}[!]${RESET} $*"; }
err()   { echo -e "  ${RED}[✗]${RESET} $*"; }
title() { echo -e "\n${BOLD}${CYAN}  ── $* ──${RESET}\n"; }

# ─── Banner ───────────────────────────────────────────────
echo -e "${CYAN}${BOLD}"
cat << 'EOF'
  ┌─────────────────────────────────────────────┐
  │   RECON AUTOMATOR — Setup & Runner v2.0     │
  │   ⚠  Solo para uso en sistemas autorizados  │
  └─────────────────────────────────────────────┘
EOF
echo -e "${RESET}"

# ─── Modo de uso ──────────────────────────────────────────
usage() {
  echo -e "
  ${BOLD}Uso:${RESET}
    $0 --install              Instalar herramientas de reconocimiento
    $0 --run -d ejemplo.com   Lanzar reconocimiento
    $0 --run -d ejemplo.com --full        Modo completo (amass)
    $0 --run -d ejemplo.com --skip-nmap   Sin escaneo de puertos

  ${BOLD}Opciones para --run:${RESET}
    -d, --domain DOMAIN    Dominio objetivo (requerido)
    -o, --output DIR       Directorio de salida (default: ./recon_results)
    --full                 Modo completo (más lento, más resultados)
    --skip-nmap            Omitir nmap
    --skip-web             Omitir fingerprinting web
    --nmap-args \"ARGS\"     Argumentos personalizados para nmap
  "
  exit 0
}

# ─── Detección de SO ──────────────────────────────────────
detect_os() {
  if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    if command -v apt-get &>/dev/null; then echo "debian"
    elif command -v yum &>/dev/null;  then echo "rhel"
    elif command -v pacman &>/dev/null; then echo "arch"
    else echo "linux"; fi
  elif [[ "$OSTYPE" == "darwin"* ]]; then echo "macos"
  else echo "unknown"; fi
}

# ─── Instalación ──────────────────────────────────────────
install_tools() {
  title "Instalando herramientas de reconocimiento"

  OS=$(detect_os)
  info "Sistema operativo detectado: ${BOLD}${OS}${RESET}"

  # Python 3
  if ! command -v python3 &>/dev/null; then
    err "Python 3 no encontrado. Por favor instálalo manualmente."
    exit 1
  fi
  ok "Python3 $(python3 --version | cut -d' ' -f2)"

  # Go (necesario para subfinder, assetfinder, httpx)
  if ! command -v go &>/dev/null; then
    warn "Go no instalado. Instalando..."
    case "$OS" in
      debian)
        sudo apt-get update -qq
        sudo apt-get install -y golang-go
        ;;
      macos)
        if command -v brew &>/dev/null; then
          brew install go
        else
          err "Instala Homebrew primero: https://brew.sh"
          exit 1
        fi
        ;;
      *)
        warn "Instala Go manualmente: https://go.dev/dl/"
        ;;
    esac
  else
    ok "Go $(go version | awk '{print $3}')"
  fi

  # Configurar GOPATH
  export GOPATH="${HOME}/go"
  export PATH="${PATH}:${GOPATH}/bin"
  echo 'export PATH="$PATH:$HOME/go/bin"' >> ~/.bashrc 2>/dev/null || true
  echo 'export PATH="$PATH:$HOME/go/bin"' >> ~/.zshrc 2>/dev/null || true

  # nmap
  title "nmap"
  if ! command -v nmap &>/dev/null; then
    case "$OS" in
      debian) sudo apt-get install -y nmap ;;
      rhel)   sudo yum install -y nmap ;;
      arch)   sudo pacman -S --noconfirm nmap ;;
      macos)  brew install nmap ;;
    esac
    ok "nmap instalado"
  else
    ok "nmap ya instalado ($(nmap --version | head -1 | awk '{print $3}'))"
  fi

  # subfinder
  title "subfinder (ProjectDiscovery)"
  if ! command -v subfinder &>/dev/null; then
    info "Instalando subfinder via Go..."
    go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest 2>/dev/null
    ok "subfinder instalado"
  else
    ok "subfinder ya instalado"
  fi

  # assetfinder
  title "assetfinder (tomnomnom)"
  if ! command -v assetfinder &>/dev/null; then
    info "Instalando assetfinder via Go..."
    go install github.com/tomnomnom/assetfinder@latest 2>/dev/null
    ok "assetfinder instalado"
  else
    ok "assetfinder ya instalado"
  fi

  # httpx
  title "httpx (ProjectDiscovery)"
  if ! command -v httpx &>/dev/null; then
    info "Instalando httpx via Go..."
    go install -v github.com/projectdiscovery/httpx/cmd/httpx@latest 2>/dev/null
    ok "httpx instalado"
  else
    ok "httpx ya instalado"
  fi

  # amass (opcional, es más pesado)
  title "amass (OWASP) — opcional"
  if ! command -v amass &>/dev/null; then
    case "$OS" in
      debian)
        warn "amass: instala manualmente desde https://github.com/owasp-amass/amass/releases"
        warn "O con snap: sudo snap install amass"
        ;;
      macos)
        brew install amass && ok "amass instalado" || warn "amass: instalación fallida"
        ;;
      *)
        warn "amass: instala desde https://github.com/owasp-amass/amass"
        ;;
    esac
  else
    ok "amass ya instalado"
  fi

  # whatweb
  title "whatweb"
  if ! command -v whatweb &>/dev/null; then
    case "$OS" in
      debian) sudo apt-get install -y whatweb && ok "whatweb instalado" || warn "whatweb: no disponible en repo" ;;
      macos)  brew install whatweb && ok "whatweb instalado" || warn "whatweb: instala desde https://github.com/urbanadventurer/WhatWeb" ;;
      *)      warn "whatweb: instala desde https://github.com/urbanadventurer/WhatWeb" ;;
    esac
  else
    ok "whatweb ya instalado"
  fi

  echo ""
  title "Resumen de herramientas"
  tools=("python3" "nmap" "subfinder" "assetfinder" "httpx" "amass" "whatweb")
  for tool in "${tools[@]}"; do
    if command -v "$tool" &>/dev/null; then
      ok "${BOLD}${tool}${RESET} — disponible"
    else
      warn "${BOLD}${tool}${RESET} — no instalado (opcional)"
    fi
  done

  echo ""
  ok "${GREEN}${BOLD}Instalación completada.${RESET}"
  info "Recarga tu shell: ${BOLD}source ~/.bashrc${RESET}"
  echo ""
}

# ─── Verificar herramientas antes de correr ───────────────
check_deps() {
  local missing=0
  for tool in python3; do
    if ! command -v "$tool" &>/dev/null; then
      err "$tool no encontrado — ejecuta: $0 --install"
      missing=1
    fi
  done
  [[ $missing -eq 1 ]] && exit 1

  # Advertencias de herramientas opcionales
  for tool in nmap subfinder assetfinder; do
    if ! command -v "$tool" &>/dev/null; then
      warn "$tool no instalado — algunas funciones serán limitadas"
    fi
  done
}

# ─── Lanzar reconocimiento ────────────────────────────────
run_recon() {
  local SCRIPT_DIR
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  local PYTHON_SCRIPT="${SCRIPT_DIR}/recon_automator.py"

  if [[ ! -f "$PYTHON_SCRIPT" ]]; then
    err "No se encontró recon_automator.py en ${SCRIPT_DIR}"
    exit 1
  fi

  check_deps

  # Pasar todos los argumentos restantes al script Python
  info "Lanzando recon_automator.py..."
  python3 "$PYTHON_SCRIPT" "$@"
}

# ─── Parsear argumentos ───────────────────────────────────
if [[ $# -eq 0 ]]; then
  usage
fi

MODE="${1:-}"
shift || true

case "$MODE" in
  --install|-i)   install_tools ;;
  --run|-r)       run_recon "$@" ;;
  --help|-h)      usage ;;
  -d|--domain)    run_recon "$MODE" "$@" ;;  # Atajo: ./run.sh -d domain.com
  *)
    err "Argumento desconocido: $MODE"
    usage
    ;;
esac
