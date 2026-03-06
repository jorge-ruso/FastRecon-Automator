[![FastRecon Automator](https://see.fontimg.com/api/rf5/RpRpW/MTdkNmE5MGYwNDY1NDcwZGJiZTRlOGY1MDI2NDU2N2YudHRm/RmFzdFJlY29uIEF1dG9tYXRvcg/sdminirobotdemo.png?r=fs&h=45&w=1000&fg=000000&bg=FFFFFF&tb=1&s=45)](https://www.fontspace.com/category/cyber)

## 1. Overview

### What is FastRecon Automator?

FastRecon Automator is a command line tool written in Python that automates the initial reconnaissance phase of a penetration test or security assessment.

Instead of manually executing multiple tools, collecting their outputs, and organizing the results into directories, this script performs the entire workflow automatically and produces a structured report ready for analysis.

The reconnaissance stage is often the longest and most repetitive part of a penetration test. FastRecon significantly reduces this process from hours to only a few minutes.

### Core Objective

Given a target domain such as `company.com`, FastRecon:

* Discovers associated subdomains
* Resolves subdomains to IP addresses
* Scans open ports
* Identifies web technologies
* Consolidates results into structured reports

The results are exported as:

* An interactive HTML report
* Plain text output
* JSON metadata

### Intended Audience

FastRecon Automator is designed for:

* Penetration testers and security auditors performing reconnaissance
* Cybersecurity students learning practical penetration testing workflows
* Bug bounty researchers
* System administrators evaluating the exposure of their own infrastructure


> [!CAUTION]
> This tool must only be used on systems for which you have explicit written authorization.\
> Unauthorized scanning or testing may violate local laws and regulations.

## 2. Operational Workflow

FastRecon Automator operates through five sequential phases. Each phase produces output that is used by the next stage.

| Phase | Tool                       | Output                       | Approx. Time |
| ----- | -------------------------- | ---------------------------- | ------------ |
| 1     | subfinder + assetfinder    | all_subdomains.txt           | ~12s         |
| 2     | Python socket (50 threads) | resolved.txt, unique_ips.txt | ~6s          |
| 3     | nmap                       | XML and TXT files per target | ~20s         |
| 4     | httpx + whatweb            | httpx_results.txt            | ~6s          |
| 5     | Python report generator    | HTML, TXT, JSON              | ~3s          |

### Phase 1: Subdomain Enumeration

`subfinder` and `assetfinder` run in parallel to identify subdomains using publicly available sources such as:

* Passive DNS records
* SSL certificate transparency logs
* Public APIs

Results from both tools are merged, duplicates are removed, and the final list is stored in:

```
all_subdomains.txt
```

When running in `--full` mode, **amass** is also used to perform a deeper passive OSINT enumeration.

### Phase 2: Bulk DNS Resolution

Each discovered subdomain is resolved to an IP address using 50 concurrent threads.

Two output files are generated:

```
resolved.txt
unique_ips.txt
```

* `resolved.txt` contains the mapping between subdomains and IP addresses
* `unique_ips.txt` contains a deduplicated list of IP addresses

Subdomains that do not resolve to a valid IP address are discarded at this stage.

### Phase 3: Port Scanning

`nmap` scans the primary domain and up to ten discovered IP addresses.

Default scan configuration:

```
-sV --top-ports 1000 -T4 --open
```

Results are stored in two formats:

* XML format for automated parsing
* Plain text format for manual review

Open ports are automatically extracted and included in the final report.

### Phase 4: Web Fingerprinting

`httpx` checks which subdomains host active HTTP or HTTPS services.

For each live host it collects:

* HTTP status codes
* Page titles
* Server headers
* Detected technologies

If `whatweb` is installed, a deeper fingerprinting process runs against the first twenty live hosts.

### Phase 5: Report Generation

All collected data is consolidated into three output formats:

* **HTML dashboard** with interactive tables
* **Plain text report** for scripting workflows
* **JSON metadata file** containing execution statistics

## 3. Tools Used

| Tool        | Function                           | Installation | Status   |
| ----------- | ---------------------------------- | ------------ | -------- |
| subfinder   | Subdomain enumeration              | go install   | Required |
| assetfinder | Alternative subdomain discovery    | go install   | Required |
| nmap        | Port and service scanning          | apt / brew   | Required |
| httpx       | Web service detection              | go install   | Required |
| amass       | Advanced passive OSINT enumeration | apt / brew   | Optional |
| whatweb     | Detailed web fingerprinting        | apt / brew   | Optional |

Required tools are necessary for the core functionality of FastRecon.

Optional tools extend the depth of reconnaissance. The script will still run without them and will fall back to simpler alternatives where possible.

## 4. Installation

### Option A: Automatic Setup (Recommended)

The provided `recon_setup.sh` script detects your operating system and installs all dependencies automatically.

```bash
# Clone the repository
git clone https://github.com/jorge-ruso/FastRecon-Automator
cd FastRecon-Automator

# Grant execution permissions
chmod +x recon_setup.sh

# Run installer
./recon_setup.sh --install
```

The installer handles installation of:

* Go
* subfinder
* assetfinder
* httpx
* nmap
* whatweb

Supported systems:

* Debian / Ubuntu
* macOS with Homebrew
* RHEL / CentOS

### Option B: Manual Installation

Prerequisites:

* Python 3.8 or newer
* Go 1.19 or newer

Install Go-based tools:

```bash
go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
go install github.com/tomnomnom/assetfinder@latest
go install github.com/projectdiscovery/httpx/cmd/httpx@latest
```

Install scanning tools:

Debian / Ubuntu:

```bash
sudo apt install nmap whatweb
```

macOS:

```bash
brew install nmap
```

#### Go PATH Configuration

After installing Go tools, ensure that `$GOPATH/bin` is included in your system PATH.

Add the following line to your `.bashrc` or `.zshrc`:

```bash
export PATH="$PATH:$HOME/go/bin"
```

Reload your shell afterward.

## 5. Usage Guide

### Basic Syntax

```
python3 recon_automator.py -d DOMAIN [options]
```

### Usage Examples

#### Basic Reconnaissance

Runs all phases using default settings.

```bash
python3 recon_automator.py -d example.com
```

#### Full Mode

Adds **amass** for deeper subdomain enumeration.

```bash
python3 recon_automator.py -d example.com --full
```

This may add 3 to 5 minutes to execution time but typically discovers more subdomains.

#### Custom Output Directory

```bash
python3 recon_automator.py -d example.com --output /tmp/audits
```

#### Custom Nmap Arguments

Default arguments:

```
-sV --top-ports 1000 -T4 --open
```

Examples:

Web ports only:

```bash
python3 recon_automator.py -d example.com --nmap-args "-sV -p 80,443,8080,8443"
```

Full port scan with NSE scripts:

```bash
python3 recon_automator.py -d example.com --nmap-args "-sV -sC -p-"
```

UDP scan:

```bash
python3 recon_automator.py -d example.com --nmap-args "-sU --top-ports 100"
```

#### Skipping Phases

Skip port scanning:

```bash
python3 recon_automator.py -d example.com --skip-nmap
```

Run only subdomain discovery and DNS resolution:

```bash
python3 recon_automator.py -d example.com --skip-nmap --skip-web
```

#### Using the Bash Wrapper

The wrapper script can also launch the Python tool.

```bash
./recon_setup.sh --run -d example.com
```

Example with additional options:

```bash
./recon_setup.sh --run -d example.com --full --output /tmp/recon
```

### Available Options

| Option        | Value     | Description                                  |
| ------------- | --------- | -------------------------------------------- |
| -d / --domain | DOMAIN    | Target domain                                |
| -o / --output | DIRECTORY | Output directory (default `./recon_results`) |
| --full        |           | Enable Amass enumeration                     |
| --nmap-args   | "ARGS"    | Custom arguments for nmap                    |
| --skip-nmap   |           | Skip port scanning                           |
| --skip-web    |           | Skip web fingerprinting                      |
| --threads     | N         | DNS resolution threads (default 50)          |

## 6. Output Directory Structure

Each execution creates a timestamped directory to avoid overwriting previous results.

```
recon_results/
└── example.com_20250115_034217/
    ├── 01_subdomains/
    │   ├── subfinder.txt
    │   ├── assetfinder.txt
    │   └── all_subdomains.txt
    ├── 02_dns/
    │   ├── resolved.txt
    │   └── unique_ips.txt
    ├── 03_ports/
    │   ├── example_com.xml
    │   └── example_com.txt
    ├── 04_web/
    │   ├── httpx_results.txt
    │   └── whatweb_*.txt
    ├── 05_screenshots/
    ├── 06_reports/
    │   ├── recon_report.html
    │   ├── recon_report.txt
    │   └── metadata.json
    └── raw_output/
```

## 7. HTML Report

The generated `recon_report.html` is a self contained interactive dashboard that opens directly in any browser.

It includes:

* Statistics summary of discovered assets
* Filterable subdomain table
* Port severity visualization
* Web host information including HTTP status and technologies
* Execution timeline with commands and durations
* Complete directory tree of generated files

#### Plain Text Report

`recon_report.txt` contains the same data in a simple format suitable for command line processing using tools such as:

* grep
* awk
* cut

It can also be imported into external reporting platforms.

## 8. Typical Penetration Testing Workflow

Example workflow using FastRecon:

1. Obtain written authorization for the target domain
2. Execute FastRecon

```
python3 recon_automator.py -d client.com --full
```

3. Open the HTML report and review findings
4. Identify high value targets such as development environments, exposed admin panels, or open remote services
5. Perform deeper analysis using tools such as Burp Suite or Metasploit
6. Include reconnaissance results in the final security assessment report

> [!WARNING]
> Always verify engagement scope before scanning.

## 9. Troubleshooting

### subfinder command not found

Go binaries are not in your PATH.

Add:

```bash
export PATH="$PATH:$HOME/go/bin"
```

Reload your shell.

### nmap operation not permitted

Some scan types require elevated privileges.

Run with sudo:

```bash
sudo python3 recon_automator.py -d example.com
```

Or use a TCP connect scan:

```
-sT
```

### Scan is too slow

Skip port scanning or limit the port range:

```bash
python3 recon_automator.py -d example.com --skip-nmap
```

```bash
python3 recon_automator.py -d example.com --nmap-args "-p 80,443,8080 -T5"
```

### Few subdomains discovered

Enable full mode:

```bash
python3 recon_automator.py -d example.com --full
```

Update subfinder sources:

```bash
subfinder -update
```

## 10. Project Information

| Field      | Information                                                                                            |
| ---------- | ------------------------------------------------------------------------------------------------------ |
| Repository | [https://github.com/jorge-ruso/FastRecon-Automator](https://github.com/jorge-ruso/FastRecon-Automator) |
| Version    | 2.0                                                                                                    |
| Language   | Python 3.8+, Bash                                                                                      |
| License    | MIT                                                                                                    |
| Author     | jorge-ruso                                                                                             |
| Platforms  | Linux (Debian, Ubuntu, RHEL), macOS                                                                    |
