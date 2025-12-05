from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QTextEdit, QListWidget, QLabel, QProgressBar,
    QComboBox, QSplitter, QTabWidget, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFileDialog, QGroupBox, QFormLayout
)
from PyQt6.QtCore import QThread, pyqtSignal, Qt, QTimer
from PyQt6.QtGui import QFont, QColor, QTextCharFormat, QTextCursor
import sys
import json
from datetime import datetime
import os
import platform
import shutil
from pathlib import Path

# Detect operating system
IS_WINDOWS = platform.system() == 'Windows'
IS_LINUX = platform.system() == 'Linux'
IS_MACOS = platform.system() == 'Darwin'

# Determine executable name based on OS
NMAP_EXECUTABLE = "nmap.exe" if IS_WINDOWS else "nmap"

# Determine if running as packaged executable or script
def get_base_path():
    """Get the base path of the application."""
    if getattr(sys, 'frozen', False):
        # Running as compiled executable (PyInstaller)
        return Path(sys._MEIPASS)
    else:
        # Running as script
        return Path(__file__).parent

BASE_PATH = get_base_path()
NMAP_BIN_PATH = BASE_PATH / "binaries" / "nmap"
NMAP_EXE = NMAP_BIN_PATH / NMAP_EXECUTABLE

# Try to import nmap, handle gracefully if not available
try:
    import nmap
    NMAP_AVAILABLE = True
    
    # Configure nmap to use local binary if available
    if NMAP_EXE.exists():
        # Set environment variable for nmap path
        nmap_bin_dir = str(NMAP_BIN_PATH.absolute())
        os.environ['PATH'] = nmap_bin_dir + os.pathsep + os.environ.get('PATH', '')
        # Try to set nmap path in the PortScanner
        try:
            # Create a test scanner to configure path
            test_scanner = nmap.PortScanner()
            # Set the nmap path directly if possible
            if hasattr(test_scanner, 'nmap_path'):
                test_scanner.nmap_path = str(NMAP_EXE.absolute())
            # The python-nmap library should find nmap in PATH
        except Exception:
            pass
except ImportError:
    NMAP_AVAILABLE = False
    nmap = None

class ScanThread(QThread):
    """Thread for running nmap scans without freezing the UI."""
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    progress_update = pyqtSignal(str)
    
    def __init__(self, target, ports, arguments):
        super().__init__()
        self.target = target
        self.ports = ports
        self.arguments = arguments
        if NMAP_AVAILABLE:
            self.nm = nmap.PortScanner()
            # Configure nmap path if local binary exists
            if NMAP_EXE.exists():
                try:
                    # Set the nmap path directly
                    if hasattr(self.nm, 'nmap_path'):
                        self.nm.nmap_path = str(NMAP_EXE.absolute())
                    # Also ensure PATH includes the binary directory
                    nmap_bin_dir = str(NMAP_BIN_PATH.absolute())
                    current_path = os.environ.get('PATH', '')
                    if nmap_bin_dir not in current_path:
                        os.environ['PATH'] = nmap_bin_dir + os.pathsep + current_path
                except (AttributeError, Exception):
                    # If attribute doesn't exist or other error, PATH should still work
                    pass
            else:
                # Check if system nmap is available and configure it
                system_nmap = shutil.which("nmap")
                if system_nmap and hasattr(self.nm, 'nmap_path'):
                    try:
                        self.nm.nmap_path = system_nmap
                    except Exception:
                        pass
        else:
            self.nm = None
        self._is_cancelled = False
    
    def cancel(self):
        """Cancel the scan."""
        self._is_cancelled = True
    
    def run(self):
        if not NMAP_AVAILABLE or self.nm is None:
            self.error.emit("Nmap is not available. Please install Nmap and python-nmap.")
            return
        
        try:
            self.progress_update.emit(f"Starting scan of {self.target}...")
            self.nm.scan(hosts=self.target, ports=self.ports, arguments=self.arguments)
            
            if not self._is_cancelled:
                self.progress_update.emit("Scan completed successfully!")
                self.finished.emit(self.nm)
        except nmap.PortScannerError as e:
            self.error.emit(f"Nmap error: {str(e)}")
        except Exception as e:
            self.error.emit(f"Error: {str(e)}")


class NmapScannerGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.nm = None
        self.scan_thread = None
        self.current_host = None
        self.init_ui()
        self.apply_dark_theme()
        
        # Check if nmap is available
        self.check_nmap_availability()
    
    def check_nmap_availability(self):
        """Check if nmap is available and show appropriate message."""
        if not NMAP_AVAILABLE:
            QMessageBox.warning(
                self,
                "Nmap Not Available",
                "The python-nmap module is not installed.\n\n"
                "Please install: pip install python-nmap\n\n"
                "The GUI will open but scanning will not work until python-nmap is installed."
            )
        elif NMAP_EXE.exists():
            # Local nmap binary found
            self.status_label.setText(f"Ready to scan (Using bundled Nmap: {NMAP_EXE.name})")
        else:
            # Check if system nmap is available
            nmap_path = shutil.which("nmap")
            if nmap_path:
                self.status_label.setText(f"Ready to scan (Using system Nmap: {Path(nmap_path).name})")
            else:
                os_name = platform.system()
                install_instructions = self.get_install_instructions(os_name)
                QMessageBox.information(
                    self,
                    "Nmap Binary Not Found",
                    f"System Nmap not found in PATH.\n\n"
                    f"Bundled Nmap expected at: {NMAP_EXE}\n\n"
                    f"{install_instructions}\n\n"
                    f"The application will try to use system Nmap if available."
                )
    
    def get_install_instructions(self, os_name):
        """Get OS-specific installation instructions."""
        if os_name == "Windows":
            return (
                "To install Nmap on Windows:\n"
                "1. Download from https://nmap.org/download.html\n"
                "2. Run the installer\n"
                "3. Or run: python download_nmap.py to bundle Nmap"
            )
        elif os_name == "Linux":
            return (
                "To install Nmap on Linux:\n"
                "Ubuntu/Debian: sudo apt-get install nmap\n"
                "Fedora/RHEL: sudo dnf install nmap\n"
                "Arch: sudo pacman -S nmap"
            )
        elif os_name == "Darwin":  # macOS
            return (
                "To install Nmap on macOS:\n"
                "Using Homebrew: brew install nmap\n"
                "Or download from https://nmap.org/download.html"
            )
        else:
            return "Please install Nmap from https://nmap.org/download.html"
    
    def init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Modern Nmap Scanner - PyQt6")
        self.setGeometry(100, 100, 1600, 900)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Top section - Controls
        controls_group = QGroupBox("Scan Configuration")
        controls_layout = QFormLayout()
        
        # Target input
        target_layout = QHBoxLayout()
        self.target_input = QLineEdit()
        self.target_input.setPlaceholderText("Enter target (IP, hostname, or CIDR)")
        self.target_input.setText("scanme.nmap.org")
        self.target_input.setMinimumWidth(300)
        target_layout.addWidget(self.target_input)
        controls_layout.addRow("Target:", target_layout)
        
        # Ports input
        ports_layout = QHBoxLayout()
        self.ports_input = QLineEdit()
        self.ports_input.setPlaceholderText("Ports (e.g., 1-1000, 80,443,8080)")
        self.ports_input.setText("1-1000")
        self.ports_input.setMinimumWidth(200)
        ports_layout.addWidget(self.ports_input)
        controls_layout.addRow("Ports:", ports_layout)
        
        # Scan type
        scan_type_layout = QHBoxLayout()
        self.scan_type = QComboBox()
        self.scan_type.addItems([
            "Quick Scan (-F)",
            "Intense Scan (-T4 -A)",
            "Stealth Scan (-sS)",
            "UDP Scan (-sU)",
            "Service Version (-sV)",
            "OS Detection (-O)",
            "Full Scan (-sS -sV -O)",
            "Aggressive Scan (-A)",
            "Ping Scan (-sn)"
        ])
        self.scan_type.setMinimumWidth(200)
        scan_type_layout.addWidget(self.scan_type)
        controls_layout.addRow("Scan Type:", scan_type_layout)
        
        # Custom arguments
        custom_args_layout = QHBoxLayout()
        self.custom_args = QLineEdit()
        self.custom_args.setPlaceholderText("Custom nmap arguments (optional)")
        custom_args_layout.addWidget(self.custom_args)
        controls_layout.addRow("Custom Args:", custom_args_layout)
        
        controls_group.setLayout(controls_layout)
        main_layout.addWidget(controls_group)
        
        # Button bar
        button_layout = QHBoxLayout()
        
        self.scan_button = QPushButton("▶ Start Scan")
        self.scan_button.setMinimumHeight(35)
        self.scan_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.scan_button.clicked.connect(self.start_scan)
        
        self.stop_button = QPushButton("⏹ Stop")
        self.stop_button.setMinimumHeight(35)
        self.stop_button.setEnabled(False)
        self.stop_button.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.stop_button.clicked.connect(self.stop_scan)
        
        self.export_button = QPushButton("💾 Export Results")
        self.export_button.setMinimumHeight(35)
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_results)
        
        self.clear_button = QPushButton("🗑 Clear")
        self.clear_button.setMinimumHeight(35)
        self.clear_button.clicked.connect(self.clear_results)
        
        button_layout.addWidget(self.scan_button)
        button_layout.addWidget(self.stop_button)
        button_layout.addWidget(self.export_button)
        button_layout.addWidget(self.clear_button)
        button_layout.addStretch()
        
        main_layout.addLayout(button_layout)
        
        # Progress bar and status
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setRange(0, 0)  # Indeterminate
        main_layout.addWidget(self.progress)
        
        self.status_label = QLabel("Ready to scan")
        self.status_label.setStyleSheet("font-weight: bold; padding: 5px;")
        main_layout.addWidget(self.status_label)
        
        # Main content area - Splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel - Hosts list
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(5, 5, 5, 5)
        
        hosts_label = QLabel("Discovered Hosts")
        hosts_label.setStyleSheet("font-size: 14px; font-weight: bold; padding: 5px;")
        left_layout.addWidget(hosts_label)
        
        self.hosts_list = QListWidget()
        self.hosts_list.setMinimumWidth(300)
        self.hosts_list.currentItemChanged.connect(self.on_host_selected)
        left_layout.addWidget(self.hosts_list)
        
        splitter.addWidget(left_panel)
        
        # Right panel - Results tabs
        self.tabs = QTabWidget()
        
        # Ports tab
        self.ports_tab = QWidget()
        ports_layout = QVBoxLayout(self.ports_tab)
        self.ports_table = QTableWidget()
        self.ports_table.setColumnCount(5)
        self.ports_table.setHorizontalHeaderLabels(["Port", "Protocol", "State", "Service", "Version"])
        self.ports_table.horizontalHeader().setStretchLastSection(True)
        self.ports_table.setAlternatingRowColors(True)
        self.ports_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        ports_layout.addWidget(self.ports_table)
        self.tabs.addTab(self.ports_tab, "📋 Ports")
        
        # Host Details tab
        self.details_text = QTextEdit()
        self.details_text.setFont(QFont("Consolas", 10))
        self.details_text.setReadOnly(True)
        self.tabs.addTab(self.details_text, "ℹ️ Host Details")
        
        # Raw Output tab
        self.raw_text = QTextEdit()
        self.raw_text.setFont(QFont("Consolas", 9))
        self.raw_text.setReadOnly(True)
        self.tabs.addTab(self.raw_text, "📄 Raw Output")
        
        # Command tab
        self.command_text = QTextEdit()
        self.command_text.setFont(QFont("Consolas", 10))
        self.command_text.setReadOnly(True)
        self.tabs.addTab(self.command_text, "⚙️ Nmap Command")
        
        splitter.addWidget(self.tabs)
        
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        
        main_layout.addWidget(splitter)
    
    def apply_dark_theme(self):
        """Apply a modern dark theme."""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
            }
            QWidget {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QLineEdit, QComboBox {
                background-color: #3c3c3c;
                border: 1px solid #555555;
                border-radius: 4px;
                padding: 5px;
                color: #ffffff;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 2px solid #4CAF50;
            }
            QPushButton {
                background-color: #3c3c3c;
                color: #ffffff;
                border: none;
                border-radius: 5px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #4c4c4c;
            }
            QPushButton:disabled {
                background-color: #2b2b2b;
                color: #666666;
            }
            QListWidget {
                background-color: #3c3c3c;
                border: 1px solid #555555;
                border-radius: 4px;
            }
            QListWidget::item {
                padding: 5px;
                border-bottom: 1px solid #555555;
            }
            QListWidget::item:selected {
                background-color: #4CAF50;
                color: white;
            }
            QListWidget::item:hover {
                background-color: #4c4c4c;
            }
            QTextEdit {
                background-color: #1e1e1e;
                border: 1px solid #555555;
                border-radius: 4px;
                color: #ffffff;
            }
            QTableWidget {
                background-color: #1e1e1e;
                border: 1px solid #555555;
                border-radius: 4px;
                gridline-color: #555555;
                color: #ffffff;
            }
            QTableWidget::item {
                padding: 5px;
            }
            QTableWidget::item:selected {
                background-color: #4CAF50;
            }
            QHeaderView::section {
                background-color: #3c3c3c;
                color: #ffffff;
                padding: 5px;
                border: none;
                border-bottom: 2px solid #4CAF50;
            }
            QTabWidget::pane {
                border: 1px solid #555555;
                background-color: #2b2b2b;
            }
            QTabBar::tab {
                background-color: #3c3c3c;
                color: #ffffff;
                padding: 8px 16px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #4CAF50;
                color: white;
            }
            QGroupBox {
                border: 2px solid #555555;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QProgressBar {
                border: 1px solid #555555;
                border-radius: 4px;
                text-align: center;
                background-color: #3c3c3c;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
            }
        """)
    
    def get_scan_arguments(self):
        """Convert scan type selection to nmap arguments."""
        scan_type = self.scan_type.currentText()
        arg_map = {
            "Quick Scan (-F)": "-F",
            "Intense Scan (-T4 -A)": "-T4 -A",
            "Stealth Scan (-sS)": "-sS",
            "UDP Scan (-sU)": "-sU",
            "Service Version (-sV)": "-sV",
            "OS Detection (-O)": "-O",
            "Full Scan (-sS -sV -O)": "-sS -sV -O",
            "Aggressive Scan (-A)": "-A",
            "Ping Scan (-sn)": "-sn"
        }
        base_args = arg_map.get(scan_type, "-F")
        
        # Add custom arguments if provided
        custom = self.custom_args.text().strip()
        if custom:
            return f"{base_args} {custom}"
        return base_args
    
    def start_scan(self):
        """Start the nmap scan."""
        if not NMAP_AVAILABLE:
            QMessageBox.critical(
                self,
                "Nmap Not Available",
                "Cannot start scan: Nmap is not installed or python-nmap module is missing.\n\n"
                "Please install:\n"
                "1. Nmap from https://nmap.org/download.html\n"
                "2. python-nmap: pip install python-nmap"
            )
            return
        
        target = self.target_input.text().strip()
        ports = self.ports_input.text().strip()
        
        if not target:
            QMessageBox.warning(self, "Input Error", "Please enter a target host or IP address")
            return
        
        if not ports:
            QMessageBox.warning(self, "Input Error", "Please enter port range or specific ports")
            return
        
        # Disable scan button, enable stop button
        self.scan_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.export_button.setEnabled(False)
        self.progress.setVisible(True)
        self.status_label.setText("Initializing scan...")
        
        # Clear previous results
        self.hosts_list.clear()
        self.ports_table.setRowCount(0)
        self.details_text.clear()
        self.raw_text.clear()
        self.command_text.clear()
        
        # Get scan arguments
        arguments = self.get_scan_arguments()
        
        # Display command
        command = f"nmap {arguments} -p {ports} {target}"
        self.command_text.setText(command)
        self.tabs.setCurrentIndex(3)  # Show command tab
        
        # Start scan thread
        self.scan_thread = ScanThread(target, ports, arguments)
        self.scan_thread.finished.connect(self.on_scan_complete)
        self.scan_thread.error.connect(self.on_scan_error)
        self.scan_thread.progress_update.connect(self.update_status)
        self.scan_thread.start()
    
    def stop_scan(self):
        """Stop the current scan."""
        if self.scan_thread and self.scan_thread.isRunning():
            self.scan_thread.cancel()
            self.scan_thread.terminate()
            self.scan_thread.wait()
        
        self.scan_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.progress.setVisible(False)
        self.status_label.setText("Scan stopped by user")
    
    def update_status(self, message):
        """Update status label."""
        self.status_label.setText(message)
    
    def on_scan_complete(self, nm):
        """Handle scan completion."""
        self.nm = nm
        self.progress.setVisible(False)
        self.scan_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.export_button.setEnabled(True)
        
        hosts = nm.all_hosts()
        
        if not hosts:
            self.status_label.setText("Scan complete - No hosts found")
            QMessageBox.information(self, "Scan Complete", "No hosts were discovered.")
            return
        
        # Populate hosts list
        self.hosts_list.clear()
        for host in hosts:
            host_info = nm[host]
            hostname = host_info.hostname() if host_info.hostname() else "Unknown"
            item_text = f"{hostname}\n{host}"
            self.hosts_list.addItem(item_text)
        
        self.status_label.setText(f"Scan complete - {len(hosts)} host(s) discovered")
        
        # Select first host
        if hosts:
            self.hosts_list.setCurrentRow(0)
            self.on_host_selected()
    
    def on_scan_error(self, error_msg):
        """Handle scan errors."""
        self.progress.setVisible(False)
        self.scan_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.status_label.setText(f"Error: {error_msg}")
        QMessageBox.critical(self, "Scan Error", f"An error occurred during the scan:\n\n{error_msg}")
    
    def on_host_selected(self):
        """Display information for the selected host."""
        if not self.nm or self.hosts_list.currentItem() is None:
            return
        
        current_item = self.hosts_list.currentItem()
        if current_item is None:
            return
        
        # Extract IP from item text (format: "hostname\nIP")
        item_text = current_item.text()
        lines = item_text.split('\n')
        host = lines[-1] if len(lines) > 1 else item_text
        
        try:
            host_info = self.nm[host]
            self.current_host = host
            
            # Update Ports table
            self.update_ports_table(host_info)
            
            # Update Host Details
            self.update_host_details(host_info, host)
            
            # Update Raw Output
            self.update_raw_output(host_info, host)
            
        except KeyError:
            QMessageBox.warning(self, "Error", f"Host {host} not found in scan results")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error displaying host information: {str(e)}")
    
    def update_ports_table(self, host_info):
        """Update the ports table with scan results."""
        self.ports_table.setRowCount(0)
        
        for proto in host_info.all_protocols():
            ports = host_info[proto].keys()
            for port in sorted(ports):
                port_info = host_info[proto][port]
                state = port_info['state']
                name = port_info.get('name', 'unknown')
                product = port_info.get('product', '')
                version = port_info.get('version', '')
                
                version_str = f"{product} {version}".strip() if product or version else "N/A"
                
                row = self.ports_table.rowCount()
                self.ports_table.insertRow(row)
                
                # Port
                port_item = QTableWidgetItem(str(port))
                self.ports_table.setItem(row, 0, port_item)
                
                # Protocol
                proto_item = QTableWidgetItem(proto)
                self.ports_table.setItem(row, 1, proto_item)
                
                # State (with color coding)
                state_item = QTableWidgetItem(state.upper())
                if state == 'open':
                    state_item.setForeground(QColor("#4CAF50"))  # Green
                elif state == 'closed':
                    state_item.setForeground(QColor("#f44336"))  # Red
                elif state == 'filtered':
                    state_item.setForeground(QColor("#ff9800"))  # Orange
                self.ports_table.setItem(row, 2, state_item)
                
                # Service
                service_item = QTableWidgetItem(name)
                self.ports_table.setItem(row, 3, service_item)
                
                # Version
                version_item = QTableWidgetItem(version_str)
                self.ports_table.setItem(row, 4, version_item)
        
        # Resize columns to content
        self.ports_table.resizeColumnsToContents()
    
    def update_host_details(self, host_info, host):
        """Update the host details text."""
        details = []
        details.append("=" * 60 + "\n")
        details.append("HOST INFORMATION\n")
        details.append("=" * 60 + "\n\n")
        
        details.append(f"IP Address: {host}\n")
        details.append(f"Hostname: {host_info.hostname() if host_info.hostname() else 'N/A'}\n")
        details.append(f"State: {host_info.state()}\n\n")
        
        # OS Detection
        if 'osmatch' in host_info and host_info['osmatch']:
            details.append("-" * 60 + "\n")
            details.append("OS DETECTION\n")
            details.append("-" * 60 + "\n")
            for osmatch in host_info['osmatch']:
                details.append(f"  • {osmatch['name']}\n")
                details.append(f"    Accuracy: {osmatch['accuracy']}%\n")
            details.append("\n")
        
        # Host Scripts
        if 'hostscript' in host_info and host_info['hostscript']:
            details.append("-" * 60 + "\n")
            details.append("HOST SCRIPTS\n")
            details.append("-" * 60 + "\n")
            for script in host_info['hostscript']:
                details.append(f"  Script: {script['id']}\n")
                if 'output' in script:
                    output_lines = script['output'].split('\n')
                    for line in output_lines:
                        if line.strip():
                            details.append(f"    {line}\n")
                details.append("\n")
        
        # Port Summary
        details.append("-" * 60 + "\n")
        details.append("PORT SUMMARY\n")
        details.append("-" * 60 + "\n")
        
        open_ports = []
        closed_ports = []
        filtered_ports = []
        
        for proto in host_info.all_protocols():
            ports = host_info[proto].keys()
            for port in ports:
                state = host_info[proto][port]['state']
                if state == 'open':
                    open_ports.append(f"{port}/{proto}")
                elif state == 'closed':
                    closed_ports.append(f"{port}/{proto}")
                elif state == 'filtered':
                    filtered_ports.append(f"{port}/{proto}")
        
        details.append(f"Open Ports: {len(open_ports)}\n")
        if open_ports:
            details.append(f"  {', '.join(open_ports)}\n")
        details.append(f"\nClosed Ports: {len(closed_ports)}\n")
        details.append(f"Filtered Ports: {len(filtered_ports)}\n")
        
        self.details_text.setText("".join(details))
    
    def update_raw_output(self, host_info, host):
        """Update the raw output text."""
        try:
            # Get CSV output
            csv_output = self.nm.csv()
            
            # Also add XML output
            xml_output = self.nm.get_nmap_last_output()
            
            raw_text = "=" * 60 + "\n"
            raw_text += "CSV OUTPUT\n"
            raw_text += "=" * 60 + "\n\n"
            raw_text += csv_output
            raw_text += "\n\n" + "=" * 60 + "\n"
            raw_text += "XML OUTPUT\n"
            raw_text += "=" * 60 + "\n\n"
            raw_text += xml_output if xml_output else "No XML output available"
            
            self.raw_text.setText(raw_text)
        except Exception as e:
            self.raw_text.setText(f"Error generating raw output: {str(e)}")
    
    def export_results(self):
        """Export scan results to a file."""
        if not self.nm:
            QMessageBox.warning(self, "Export Error", "No scan results to export")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Scan Results",
            f"nmap_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            "JSON Files (*.json);;Text Files (*.txt);;All Files (*)"
        )
        
        if not file_path:
            return
        
        try:
            if file_path.endswith('.json'):
                self.export_json(file_path)
            else:
                self.export_text(file_path)
            
            QMessageBox.information(self, "Export Success", f"Results exported to:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export results:\n{str(e)}")
    
    def export_json(self, file_path):
        """Export results as JSON."""
        results = {
            "scan_info": {
                "timestamp": datetime.now().isoformat(),
                "command": self.command_text.toPlainText()
            },
            "hosts": {}
        }
        
        for host in self.nm.all_hosts():
            host_info = self.nm[host]
            host_data = {
                "hostname": host_info.hostname(),
                "state": host_info.state(),
                "ports": {}
            }
            
            for proto in host_info.all_protocols():
                host_data["ports"][proto] = {}
                for port in host_info[proto].keys():
                    port_info = host_info[proto][port]
                    host_data["ports"][proto][str(port)] = {
                        "state": port_info['state'],
                        "name": port_info.get('name', ''),
                        "product": port_info.get('product', ''),
                        "version": port_info.get('version', ''),
                        "extrainfo": port_info.get('extrainfo', '')
                    }
            
            if 'osmatch' in host_info:
                host_data["os"] = host_info['osmatch']
            
            results["hosts"][host] = host_data
        
        with open(file_path, 'w') as f:
            json.dump(results, f, indent=2)
    
    def export_text(self, file_path):
        """Export results as text."""
        with open(file_path, 'w') as f:
            f.write("NMAP SCAN RESULTS\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"Command: {self.command_text.toPlainText()}\n")
            f.write(f"Timestamp: {datetime.now().isoformat()}\n\n")
            
            for host in self.nm.all_hosts():
                host_info = self.nm[host]
                f.write(f"\nHost: {host}\n")
                f.write(f"Hostname: {host_info.hostname() or 'N/A'}\n")
                f.write(f"State: {host_info.state()}\n")
                f.write("-" * 60 + "\n")
                
                for proto in host_info.all_protocols():
                    ports = host_info[proto].keys()
                    for port in sorted(ports):
                        port_info = host_info[proto][port]
                        f.write(f"Port {port}/{proto}: {port_info['state']}\n")
                        if port_info.get('name'):
                            f.write(f"  Service: {port_info['name']}\n")
                        if port_info.get('product'):
                            f.write(f"  Product: {port_info['product']}\n")
                        if port_info.get('version'):
                            f.write(f"  Version: {port_info['version']}\n")
                f.write("\n")
    
    def clear_results(self):
        """Clear all scan results."""
        reply = QMessageBox.question(
            self,
            "Clear Results",
            "Are you sure you want to clear all results?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.nm = None
            self.hosts_list.clear()
            self.ports_table.setRowCount(0)
            self.details_text.clear()
            self.raw_text.clear()
            self.command_text.clear()
            self.export_button.setEnabled(False)
            self.status_label.setText("Results cleared")


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Use Fusion style for better cross-platform appearance
    
    window = NmapScannerGUI()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

