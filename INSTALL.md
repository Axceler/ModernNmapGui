# Installation Guide

## Quick Start

### Prerequisites

- **Python 3.8 or higher**
- **Nmap** (can be installed system-wide or bundled)
- **PyQt6** (will be installed automatically)
- **python-nmap** (optional, for better integration)

### Step 1: Install Python Dependencies

```bash
pip install PyQt6 python-nmap
```

Or on Linux/macOS:
```bash
pip3 install PyQt6 python-nmap
```

**Note:** If `python-nmap` fails to install (common on Python 3.13+), the application will still work if Nmap is installed system-wide.

### Step 2: Install Nmap

#### Windows

**Option A: Download Installer (Recommended)**
1. Visit [https://nmap.org/download.html](https://nmap.org/download.html)
2. Download the Windows installer
3. Run the installer and follow the setup wizard
4. Nmap will be added to your system PATH automatically

**Option B: Using Chocolatey**
```bash
choco install nmap
```

**Option C: Using winget**
```bash
winget install Nmap.Nmap
```

#### Linux

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install nmap
```

**Fedora/RHEL:**
```bash
sudo dnf install nmap
```

**Arch Linux:**
```bash
sudo pacman -S nmap
```

#### macOS

**Using Homebrew (Recommended):**
```bash
brew install nmap
```

**Or download from:**
Visit [https://nmap.org/download.html](https://nmap.org/download.html)

### Step 3: Verify Installation

**Check Python:**
```bash
python --version
# or
python3 --version
```

**Check Nmap:**
```bash
nmap --version
```

**Check PyQt6:**
```bash
python -c "import PyQt6; print('PyQt6 installed')"
```

### Step 4: Run the Application

**Windows:**
```bash
python nmap_gui.py
# or
py nmap_gui.py
```

**Linux/macOS:**
```bash
python3 nmap_gui.py
# or
python nmap_gui.py
```

## Troubleshooting

### "Nmap not found" Error

**Solution 1: Install Nmap System-Wide**
- Follow Step 2 above to install Nmap
- Ensure it's added to your system PATH
- Restart your terminal/command prompt

**Solution 2: Bundle Nmap with Application**
1. Install Nmap system-wide first
2. Copy `nmap.exe` (Windows) or `nmap` (Linux/macOS) to `binaries/nmap/` folder
3. Create the directory if it doesn't exist:
   ```bash
   mkdir -p binaries/nmap
   ```
4. Copy Nmap executable:
   - Windows: Copy from `C:\Program Files (x86)\Nmap\nmap.exe`
   - Linux: Copy from `/usr/bin/nmap`
   - macOS: Copy from `/usr/local/bin/nmap` or `/opt/homebrew/bin/nmap`

### "PyQt6 not found" Error

```bash
pip install PyQt6
# or
pip3 install PyQt6
```

### "python-nmap not found" Error

This is optional. The application will work without it if Nmap is installed system-wide.

If you want to install it:
```bash
pip install python-nmap
```

**Note:** May not work on Python 3.13+. The application handles this gracefully.

### Permission Errors (Linux/macOS)

Some scan types require root privileges:
```bash
sudo python3 nmap_gui.py
```

**Note:** Most scans work without root. Only SYN scans require elevated privileges.

### GUI Not Displaying (Linux)

If running on Linux without a display server:
```bash
export DISPLAY=:0
python3 nmap_gui.py
```

Or use Xvfb for headless testing:
```bash
xvfb-run python3 nmap_gui.py
```

## System Requirements

### Minimum Requirements
- **OS:** Windows 7+, Linux (any modern distribution), macOS 10.12+
- **Python:** 3.8 or higher
- **RAM:** 512 MB
- **Disk Space:** 50 MB (plus Nmap installation ~100 MB)

### Recommended Requirements
- **OS:** Windows 10+, Linux (Ubuntu 20.04+), macOS 11+
- **Python:** 3.10 or higher
- **RAM:** 2 GB
- **Disk Space:** 200 MB

## Advanced Installation

### Virtual Environment (Recommended)

**Create virtual environment:**
```bash
python -m venv venv
```

**Activate virtual environment:**

Windows:
```bash
venv\Scripts\activate
```

Linux/macOS:
```bash
source venv/bin/activate
```

**Install dependencies:**
```bash
pip install PyQt6 python-nmap
```

**Run application:**
```bash
python nmap_gui.py
```

### Development Installation

If you plan to modify the code:

```bash
# Clone or download the repository
cd Simple-Port-Scanner

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows: venv\Scripts\activate
# Linux/macOS: source venv/bin/activate

# Install dependencies
pip install PyQt6 python-nmap

# Run application
python nmap_gui.py
```

## Post-Installation

After installation, you can:

1. **Test the application:**
   - Run `python nmap_gui.py`
   - Try scanning `scanme.nmap.org` (official Nmap test host)
   - Use port range `1-1000` for quick testing

2. **Verify Nmap detection:**
   - The status bar will show "Ready to scan (Using system Nmap)" if detected
   - Or "Ready to scan (Using bundled Nmap)" if using bundled version

3. **Start scanning:**
   - Enter a target (IP, hostname, or CIDR)
   - Specify ports (e.g., `80,443` or `1-1000`)
   - Select scan type
   - Click "Start Scan"

## Uninstallation

### Remove Application

Simply delete the `nmap_gui.py` file and any bundled binaries.

### Remove Dependencies

**Remove Python packages:**
```bash
pip uninstall PyQt6 python-nmap
```

**Remove Nmap (if installed system-wide):**

Windows:
- Use "Add or Remove Programs" in Windows Settings
- Or: `choco uninstall nmap`

Linux:
```bash
sudo apt-get remove nmap  # Ubuntu/Debian
sudo dnf remove nmap      # Fedora/RHEL
sudo pacman -R nmap       # Arch
```

macOS:
```bash
brew uninstall nmap
```

## Getting Help

If you encounter issues:

1. Check that all prerequisites are installed
2. Verify Nmap is accessible: `nmap --version`
3. Check Python version: `python --version`
4. Review the troubleshooting section above
5. Ensure you have network connectivity
6. Try scanning a local target first (e.g., `localhost`)

## Additional Resources

- **Nmap Official Site:** [https://nmap.org](https://nmap.org)
- **Nmap Documentation:** [https://nmap.org/docs.html](https://nmap.org/docs.html)
- **PyQt6 Documentation:** [https://www.riverbankcomputing.com/static/Docs/PyQt6/](https://www.riverbankcomputing.com/static/Docs/PyQt6/)

---

**Note:** This application is for authorized network scanning only. Always ensure you have permission to scan target networks.

