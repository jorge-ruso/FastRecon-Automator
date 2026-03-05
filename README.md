🔍
FastRecon Automator
OSINT Reconnaissance Automation Tool
Project Description & User Manual
github.com/jorge-ruso/FastRecon-Automator
v2.0  ·  2025


1. What is FastRecon Automator?
FastRecon Automator is a command-line tool written in Python that automates the initial reconnaissance phase of a penetration test or security audit. Instead of manually running five or six different tools, copying outputs and organizing them into folders by hand, this script does all of that automatically — and generates a polished final report ready for review.

The reconnaissance phase is typically the longest and most repetitive part of a pentest. With FastRecon, that process is reduced from hours to just a few minutes.

🎯  Core objective
Given a target domain (e.g. company.com), FastRecon discovers all its subdomains, resolves them to IPs, scans open ports, detects web technologies, and consolidates everything into an interactive HTML report plus plain text and JSON outputs.

Who is it for?
    • Pentesters and security auditors during the initial reconnaissance phase
    • Cybersecurity students learning the real-world pentest workflow
    • Bug hunters participating in bug bounty programs
    • System administrators who want to assess their own domain's exposure

⚠  This tool is intended exclusively for use on systems you have explicit written authorization to test. Unauthorized use is illegal.

2. How does it work? — The 5 phases
The script runs 5 phases in sequence. Each phase feeds its results into the next one:

Phase	Tool	Output	Time
1 — Subdomains	subfinder + assetfinder	all_subdomains.txt	~12s
2 — DNS	socket (50 threads)	resolved.txt + unique_ips.txt	~6s
3 — Ports	nmap -sV --top-ports 1000	*.xml + *.txt per target	~20s
4 — Web	httpx + whatweb	httpx_results.txt	~6s
5 — Report	Python (generator)	report.html + .txt + .json	~3s

Phase 1 — Subdomain enumeration
subfinder and assetfinder are launched in parallel to find all subdomains of the target domain from public sources: passive DNS records, SSL certificate transparency logs, and public APIs. Results from both tools are merged and deduplicated, then saved to all_subdomains.txt. When running in --full mode, amass is also included for a deeper search.
Phase 2 — Bulk DNS resolution
Every discovered subdomain is resolved to an IP address using 50 concurrent threads. This produces two output files: resolved.txt (subdomain → IP mapping) and unique_ips.txt (deduplicated IP list). Any subdomain that does not resolve to a live IP is discarded at this stage.
Phase 3 — Port scanning (nmap)
nmap scans the main domain and up to 10 of the discovered IPs. By default it runs version detection (-sV) against the 1000 most common ports. Results are saved in both XML format (for machine parsing) and plain text (for human reading). Open ports are automatically extracted and included in the final report.
Phase 4 — Web fingerprinting
httpx checks which subdomains have active HTTP or HTTPS services, captures response status codes and page titles, and detects technologies such as nginx, WordPress, PHP and others. If whatweb is installed, it performs a deeper technology fingerprint on the first 20 live hosts.
Phase 5 — Report generation
All collected data is consolidated into three output formats: an interactive HTML dashboard with filterable tables, a plain text report for scripting and grep workflows, and a JSON metadata file containing execution statistics and a summary of findings.

3. Tools used
Tool	Function	Install	Status
subfinder	Subdomain enumeration	go install	Required
assetfinder	Alternative subdomain finder	go install	Required
nmap	Port & service scanning	apt/brew install	Required
httpx	Web check + tech detection	go install	Required
amass	Advanced passive OSINT	apt/brew install	Optional
whatweb	Detailed web fingerprinting	apt/brew install	Optional

Tools listed as Required are needed for core functionality. Optional tools add more depth to the results — the script will still run without them, falling back to simpler alternatives where possible.

4. Installation
Option A — Automatic setup (recommended)
The included recon_setup.sh script detects your operating system and installs all dependencies automatically:

# Clone the repository
git clone https://github.com/jorge-ruso/FastRecon-Automator
cd FastRecon-Automator

# Give permissions and run the installer
chmod +x recon_setup.sh
./recon_setup.sh --install

The installer handles Go, subfinder, assetfinder, httpx, nmap and whatweb. It is compatible with Debian/Ubuntu, macOS via Homebrew, and RHEL/CentOS.
Option B — Manual installation
If you prefer to install each tool yourself:

# Prerequisites: Python 3.8+ and Go 1.19+

# Go-based tools
go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
go install github.com/tomnomnom/assetfinder@latest
go install github.com/projectdiscovery/httpx/cmd/httpx@latest

# nmap on Debian / Ubuntu
sudo apt install nmap whatweb

# nmap on macOS
brew install nmap

💡  Go PATH tip
After installing Go tools, make sure $GOPATH/bin is in your PATH. Add this line to ~/.bashrc or ~/.zshrc and reload your shell:  export PATH="$PATH:$HOME/go/bin"

5. User Manual
Basic syntax
python3 recon_automator.py -d DOMAIN [options]

Usage examples
Basic reconnaissance
The simplest possible usage. Runs all five phases with default settings:
python3 recon_automator.py -d example.com

Full mode (more results, slower)
Adds amass to the enumeration phase. Expect 3 to 5 extra minutes, but significantly more subdomain coverage:
python3 recon_automator.py -d example.com --full

Custom output directory
By default results are saved under ./recon_results. Override this with --output:
python3 recon_automator.py -d example.com --output /tmp/audits

Custom nmap arguments
Pass any nmap flags directly via --nmap-args. The default is -sV --top-ports 1000 -T4 --open:
# Web ports only
python3 recon_automator.py -d example.com --nmap-args "-sV -p 80,443,8080,8443"

# Full port scan with NSE scripts
python3 recon_automator.py -d example.com --nmap-args "-sV -sC -p-"

# UDP scan
python3 recon_automator.py -d example.com --nmap-args "-sU --top-ports 100"

Skip specific phases
# Skip port scanning (much faster overall)
python3 recon_automator.py -d example.com --skip-nmap

# Subdomains and DNS resolution only
python3 recon_automator.py -d example.com --skip-nmap --skip-web

Using the Bash wrapper
recon_setup.sh can also launch the Python script directly:
./recon_setup.sh --run -d example.com
./recon_setup.sh --run -d example.com --full --output /tmp/recon

All available options
Option	Value	Description
-d / --domain	DOMAIN	Target domain (required)
-o / --output	DIRECTORY	Output folder (default: ./recon_results)
--full	—	Enables amass for a more thorough search
--nmap-args	"ARGS"	Custom arguments passed directly to nmap
--skip-nmap	—	Skip the port scanning phase entirely
--skip-web	—	Skip the web fingerprinting phase
--threads	N	Threads for DNS resolution (default: 50)

6. Generated output structure
Each run creates a new timestamped folder inside the output directory, so previous results are never overwritten:

recon_results/
└── example.com_20250115_034217/
    ├── 01_subdomains/
    │   ├── subfinder.txt        ← raw subfinder output
    │   ├── assetfinder.txt      ← raw assetfinder output
    │   └── all_subdomains.txt   ← merged, deduplicated list
    ├── 02_dns/
    │   ├── resolved.txt         ← subdomain → IP mapping
    │   └── unique_ips.txt       ← unique IPs only
    ├── 03_ports/
    │   ├── example_com.xml      ← nmap XML (machine-parseable)
    │   └── example_com.txt      ← nmap plain text
    ├── 04_web/
    │   ├── httpx_results.txt    ← live web hosts + technologies
    │   └── whatweb_*.txt        ← detailed fingerprints
    ├── 05_screenshots/          ← (future: gowitness integration)
    ├── 06_reports/
    │   ├── recon_report.html    ← interactive HTML dashboard
    │   ├── recon_report.txt     ← plain text report
    │   └── metadata.json        ← execution stats and summary
    └── raw_output/              ← unprocessed tool outputs

7. The HTML Report
The generated recon_report.html is a self-contained interactive dashboard. It requires no web server and opens directly in any browser. It includes:

    • Stats panel — summary counts of subdomains, IPs, open ports and web hosts
    • Filterable subdomain table — real-time search by hostname, IP or technology
    • Port severity view — color-coded: critical (SSH/RDP/FTP), high, medium, normal
    • Web hosts table — HTTP status, page title, detected stack and server header
    • Phase timeline — every executed step with the exact command and duration
    • Directory map — full tree of all generated output files

📄  Plain text report
recon_report.txt contains the same data in plain format, making it easy to process with grep, awk, cut or to import into other reporting tools and ticket systems.

8. Typical pentest workflow
Here is how FastRecon fits into a real engagement:

    1. Obtain written authorization from the client covering the target domain
    2. Run FastRecon: python3 recon_automator.py -d client.com --full
    3. Open the HTML report in a browser and review the findings
    4. Prioritize targets: exposed dev environments, admin panels, anonymous FTP, public RDP
    5. Investigate high-priority findings manually using Burp Suite, Metasploit, or similar tools
    6. Reference the recon results throughout the final audit report

⚠  Always verify the engagement scope before scanning. Only test domains and subdomains explicitly listed in your authorization agreement.

9. Troubleshooting
"command not found: subfinder"
Go binaries are not in your PATH. Add the following to ~/.bashrc or ~/.zshrc and reload:
export PATH="$PATH:$HOME/go/bin"
"nmap: Operation not permitted"
Certain nmap scan types require root privileges. Either run the script with sudo, or switch to a TCP connect scan using -sT:
sudo python3 recon_automator.py -d example.com
The scan is too slow
Skip port scanning to speed things up significantly, or narrow the port range and increase the timing template:
python3 recon_automator.py -d example.com --skip-nmap
python3 recon_automator.py -d example.com --nmap-args "-p 80,443,8080 -T5"
Too few subdomains found
Enable full mode to include amass, or update subfinder's data sources:
python3 recon_automator.py -d example.com --full
subfinder -update
Authentication error on push to GitHub
GitHub no longer accepts password authentication over HTTPS. Generate a Personal Access Token at Settings → Developer Settings → Personal access tokens, then use it as the password when prompted.

10. Project information
Repository	github.com/jorge-ruso/FastRecon-Automator
Version	2.0
Language	Python 3.8+ / Bash
License	MIT — Authorized use only
Author	jorge-ruso
Platforms	Linux (Debian/Ubuntu/RHEL), macOS

🔍
FastRecon Automator
Automatizador de Reconocimiento OSINT
Descripción del Proyecto + Manual de Uso
github.com/jorge-ruso/FastRecon-Automator
v2.0  ·  2025



1. ¿Qué es FastRecon Automator?
FastRecon Automator es una herramienta de línea de comandos escrita en Python que automatiza la fase inicial de reconocimiento en un pentest o auditoría de seguridad. En lugar de ejecutar manualmente cinco o seis herramientas distintas, copiar resultados y organizarlos en carpetas, este script hace todo ese trabajo de forma automática y genera un reporte final listo para revisar.

La fase de reconocimiento es la más larga y tediosa de un pentest. Con esta herramienta se puede reducir de horas a minutos.

🎯  Objetivo principal
Dado un dominio como objetivo (ej: empresa.com), FastRecon descubre todos sus subdominios, resuelve sus IPs, escanea puertos abiertos, detecta tecnologías web y lo consolida todo en un reporte HTML interactivo + texto plano.

¿Para quién es?
    • Pentesters y auditores de seguridad en sus fases iniciales de reconocimiento
    • Estudiantes de ciberseguridad aprendiendo el flujo de trabajo de un pentest
    • Bug hunters en programas de recompensas (bug bounty)
    • Administradores de sistemas verificando la exposición de su propio dominio

⚠  Esta herramienta es únicamente para uso en sistemas sobre los que tienes autorización explícita. El uso no autorizado es ilegal.

2. ¿Cómo funciona? — Las 5 fases
El script ejecuta 5 fases en secuencia, cada una alimentando a la siguiente:

Fase	Herramienta	Salida	Tiempo
1 — Subdominios	subfinder + assetfinder	all_subdomains.txt	~12s
2 — DNS	socket (50 threads)	resolved.txt + unique_ips.txt	~6s
3 — Puertos	nmap -sV --top-ports 1000	*.xml + *.txt por target	~20s
4 — Web	httpx + whatweb	httpx_results.txt	~6s
5 — Reporte	Python (generador)	report.html + .txt + .json	~3s

Fase 1 — Enumeración de subdominios
Se lanzan subfinder y assetfinder en paralelo para buscar todos los subdominios del dominio objetivo en fuentes públicas (DNS pasivo, certificados SSL, APIs públicas). Los resultados se combinan, deduplicando repetidos, y se guardan en all_subdomains.txt. En modo --full también se ejecuta amass para una búsqueda más exhaustiva.
Fase 2 — Resolución DNS masiva
Se toman todos los subdominios encontrados y se resuelven a IPs usando 50 hilos en paralelo. Esto genera dos archivos: resolved.txt (subdominio → IP) y unique_ips.txt (solo las IPs únicas). Aquí se descarta cualquier subdominio que no resuelva a una IP real.
Fase 3 — Escaneo de puertos (nmap)
Se usa nmap para escanear el dominio principal y las IPs descubiertas. Por defecto se escanean los 1000 puertos más comunes con detección de versiones (-sV). Los resultados se guardan en XML y texto plano, y se parsean automáticamente para extraer los puertos abiertos.
Fase 4 — Fingerprinting web
httpx verifica qué subdominios tienen servicios HTTP/HTTPS activos, obtiene el código de respuesta, el título de la página y detecta tecnologías (nginx, WordPress, PHP, etc.). Opcionalmente whatweb profundiza en los primeros 20 hosts para obtener más detalles.
Fase 5 — Generación de reportes
Se consolidan todos los resultados en tres formatos: un reporte HTML interactivo con tablas filtrables y visualización de puertos, un archivo de texto plano para procesamiento adicional, y un JSON con metadata de la ejecución.

3. Herramientas utilizadas
Herramienta	Función	Instalación	Estado
subfinder	Enumeración de subdominios	go install	Requerida
assetfinder	Subdominios alternativos	go install	Requerida
nmap	Escaneo de puertos/servicios	apt/brew install	Requerida
httpx	Verificación web + tech	go install	Requerida
amass	OSINT pasivo avanzado	apt/brew install	Opcional
whatweb	Fingerprinting web detallado	apt/brew install	Opcional

Las herramientas marcadas como 'Requeridas' son necesarias para el funcionamiento básico. Las 'Opcionales' añaden profundidad pero el script funciona sin ellas, usando métodos alternativos.

4. Instalación
Opción A — Instalación automática (recomendada)
El script recon_setup.sh detecta el sistema operativo e instala todas las dependencias automáticamente:

# Clonar el repositorio
git clone https://github.com/jorge-ruso/FastRecon-Automator
cd FastRecon-Automator

# Dar permisos y ejecutar instalador
chmod +x recon_setup.sh
./recon_setup.sh --install

El instalador se encarga de: instalar Go, subfinder, assetfinder, httpx, nmap y whatweb. Compatible con Debian/Ubuntu, macOS (Homebrew) y RHEL/CentOS.
Opción B — Instalación manual
Si prefieres instalar las herramientas tú mismo:

# Requisitos: Python 3.8+ y Go 1.19+

# Herramientas Go
go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
go install github.com/tomnomnom/assetfinder@latest
go install github.com/projectdiscovery/httpx/cmd/httpx@latest

# nmap (Debian/Ubuntu)
sudo apt install nmap whatweb

# nmap (macOS)
brew install nmap

💡  PATH de Go
Después de instalar herramientas con Go, asegúrate de que $GOPATH/bin está en tu PATH. Añade esta línea a tu ~/.bashrc o ~/.zshrc:  export PATH="$PATH:$HOME/go/bin"

5. Manual de uso
Sintaxis básica
python3 recon_automator.py -d DOMINIO [opciones]

Ejemplos de uso
Reconocimiento básico
El uso más sencillo. Ejecuta todas las fases en modo estándar:
python3 recon_automator.py -d ejemplo.com

Modo completo (más resultados, más lento)
Añade amass al proceso de enumeración. Puede tardar 3-5 minutos extra pero descubre más subdominios:
python3 recon_automator.py -d ejemplo.com --full

Directorio de salida personalizado
python3 recon_automator.py -d ejemplo.com --output /tmp/auditorias

Escaneo nmap personalizado
Puedes pasar tus propios argumentos a nmap. Por defecto usa -sV --top-ports 1000 -T4 --open:
# Solo puertos web
python3 recon_automator.py -d ejemplo.com --nmap-args "-sV -p 80,443,8080,8443"

# Escaneo completo con scripts NSE
python3 recon_automator.py -d ejemplo.com --nmap-args "-sV -sC -p-"

# Solo UDP
python3 recon_automator.py -d ejemplo.com --nmap-args "-sU --top-ports 100"

Saltar fases específicas
# Sin escaneo de puertos (más rápido)
python3 recon_automator.py -d ejemplo.com --skip-nmap

# Solo subdominios y DNS
python3 recon_automator.py -d ejemplo.com --skip-nmap --skip-web

Usando el wrapper Bash
# Equivalente a llamar al script Python directamente
./recon_setup.sh --run -d ejemplo.com
./recon_setup.sh --run -d ejemplo.com --full --output /tmp/recon

Todas las opciones disponibles
Opción	Valor	Descripción
-d / --domain	DOMINIO	Dominio objetivo (requerido)
-o / --output	DIRECTORIO	Carpeta de salida (default: ./recon_results)
--full	—	Activa amass para búsqueda más exhaustiva
--nmap-args	"ARGS"	Argumentos personalizados para nmap
--skip-nmap	—	Omite el escaneo de puertos
--skip-web	—	Omite el fingerprinting web
--threads	N	Hilos para resolución DNS (default: 50)

6. Estructura de archivos generada
Por cada ejecución se crea una carpeta con timestamp para evitar sobrescribir resultados anteriores:

recon_results/
└── ejemplo.com_20250115_034217/
    ├── 01_subdomains/
    │   ├── subfinder.txt       ← Resultados de subfinder
    │   ├── assetfinder.txt     ← Resultados de assetfinder
    │   └── all_subdomains.txt  ← Lista consolidada y deduplicada
    ├── 02_dns/
    │   ├── resolved.txt        ← subdominio → IP
    │   └── unique_ips.txt      ← Solo IPs únicas
    ├── 03_ports/
    │   ├── ejemplo_com.xml     ← Nmap en XML (parseable)
    │   └── ejemplo_com.txt     ← Nmap en texto plano
    ├── 04_web/
    │   ├── httpx_results.txt   ← Hosts HTTP activos + tech
    │   └── whatweb_*.txt       ← Fingerprinting detallado
    ├── 05_screenshots/         ← (futuro: gowitness)
    ├── 06_reports/
    │   ├── recon_report.html   ← Reporte interactivo
    │   ├── recon_report.txt    ← Reporte en texto plano
    │   └── metadata.json       ← Stats de la ejecución
    └── raw_output/             ← Salida cruda de cada herramienta

7. El reporte HTML
El archivo recon_report.html es un dashboard interactivo que no requiere servidor web, se abre directamente en el navegador. Incluye:

    • Panel de estadísticas: resumen de subdominios, IPs, puertos y hosts web
    • Tabla de subdominios filtrable: busca en tiempo real por nombre, IP o tecnología
    • Visualización de puertos por severidad: crítico (SSH/RDP/FTP), alto, medio, normal
    • Tabla de hosts web: status HTTP, título, tecnología detectada y servidor
    • Timeline de fases: muestra cada paso ejecutado con el comando usado y duración
    • Estructura de directorios: mapa de todos los archivos generados

📄  Reporte de texto plano
El archivo recon_report.txt contiene la misma información en formato plano, ideal para procesarlo con grep, awk, o importarlo a otras herramientas de reporting.

8. Flujo típico de un pentest
Así es como FastRecon encaja en el flujo de trabajo real:

    1. Obtener autorización escrita del cliente para el dominio objetivo
    2. Ejecutar FastRecon: python3 recon_automator.py -d cliente.com --full
    3. Revisar el reporte HTML en el navegador, identificar hallazgos interesantes
    4. Priorizar: subdominios de desarrollo, paneles admin expuestos, FTP anónimo, RDP público
    5. Profundizar manualmente en los hallazgos con herramientas específicas (Burp Suite, Metasploit, etc.)
    6. Incluir los resultados de reconocimiento en el informe final de auditoría

⚠  Recuerda siempre verificar el scope. Solo escanea dominios y subdominios que estén dentro del alcance autorizado explícitamente.

9. Solución de problemas frecuentes
"command not found: subfinder"
Go no está en el PATH. Añade esta línea a tu .bashrc o .zshrc y recarga:
export PATH="$PATH:$HOME/go/bin"
"nmap: Operation not permitted"
Algunos tipos de escaneo nmap requieren privilegios de root. Ejecuta con sudo o usa el flag -sT en lugar de -sS:
sudo python3 recon_automator.py -d ejemplo.com
Demasiado lento
Usa --skip-nmap para saltar el escaneo de puertos (que es el paso más lento) o reduce el rango de puertos:
python3 recon_automator.py -d ejemplo.com --nmap-args "-p 80,443,8080 -T5"
Pocos subdominios encontrados
Activa el modo completo para incluir amass, o verifica que subfinder esté actualizado:
python3 recon_automator.py -d ejemplo.com --full
subfinder -update

10. Información del proyecto
Repositorio	github.com/jorge-ruso/FastRecon-Automator
Versión	2.0
Lenguaje	Python 3.8+ / Bash
Licencia	MIT — Solo para uso autorizado
Autor	jorge-ruso
Plataformas	Linux (Debian/Ubuntu/RHEL), macOS
