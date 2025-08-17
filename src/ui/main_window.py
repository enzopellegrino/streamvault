"""
Main Window - Interfaccia grafica principale di StreamVault
"""

from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QPushButton, QLineEdit, QLabel, QTextEdit, 
                            QGroupBox, QSpinBox, QCheckBox, QMessageBox,
                            QStatusBar, QSplitter)
from PyQt5.QtCore import QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QPixmap, QIcon
import logging

logger = logging.getLogger(__name__)

class MainWindow(QMainWindow):
    # Segnali per comunicazione con l'app principale
    start_capture_signal = pyqtSignal(str)  # URL del tab
    stop_capture_signal = pyqtSignal()
    start_stream_signal = pyqtSignal(dict)  # Configurazione SRT
    stop_stream_signal = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.setup_status()
        
    def setup_ui(self):
        """Configura l'interfaccia utente"""
        self.setWindowTitle("StreamVault - Chrome Tab to SRT Streamer")
        self.setMinimumSize(800, 600)
        
        # Widget centrale
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Layout principale
        main_layout = QVBoxLayout(central_widget)
        
        # Splitter per dividere controlli e log
        splitter = QSplitter()
        main_layout.addWidget(splitter)
        
        # Pannello controlli
        controls_widget = QWidget()
        controls_layout = QVBoxLayout(controls_widget)
        
        # Sezione Chrome Capture
        capture_group = self.create_capture_group()
        controls_layout.addWidget(capture_group)
        
        # Sezione SRT Streaming
        stream_group = self.create_stream_group()
        controls_layout.addWidget(stream_group)
        
        # Sezione Status
        status_group = self.create_status_group()
        controls_layout.addWidget(status_group)
        
        # Log area
        log_group = self.create_log_group()
        
        # Aggiungi al splitter
        splitter.addWidget(controls_widget)
        splitter.addWidget(log_group)
        splitter.setSizes([400, 400])
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Pronto")
        
    def create_capture_group(self):
        """Crea il gruppo controlli cattura"""
        group = QGroupBox("Chrome Tab Capture")
        layout = QVBoxLayout(group)
        
        # URL input
        url_layout = QHBoxLayout()
        url_layout.addWidget(QLabel("URL Tab:"))
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://example.com o lascia vuoto per tab attivo")
        url_layout.addWidget(self.url_input)
        layout.addLayout(url_layout)
        
        # Opzioni cattura
        options_layout = QHBoxLayout()
        self.fullscreen_check = QCheckBox("Modalità fullscreen")
        self.fullscreen_check.setChecked(True)
        options_layout.addWidget(self.fullscreen_check)
        
        self.fps_label = QLabel("FPS:")
        self.fps_spinbox = QSpinBox()
        self.fps_spinbox.setRange(1, 60)
        self.fps_spinbox.setValue(30)
        options_layout.addWidget(self.fps_label)
        options_layout.addWidget(self.fps_spinbox)
        layout.addLayout(options_layout)
        
        # Bottoni controllo
        buttons_layout = QHBoxLayout()
        self.start_capture_btn = QPushButton("Avvia Cattura")
        self.stop_capture_btn = QPushButton("Ferma Cattura")
        self.stop_capture_btn.setEnabled(False)
        
        self.start_capture_btn.clicked.connect(self.on_start_capture)
        self.stop_capture_btn.clicked.connect(self.on_stop_capture)
        
        buttons_layout.addWidget(self.start_capture_btn)
        buttons_layout.addWidget(self.stop_capture_btn)
        layout.addLayout(buttons_layout)
        
        return group
        
    def create_stream_group(self):
        """Crea il gruppo controlli streaming"""
        group = QGroupBox("SRT Streaming")
        layout = QVBoxLayout(group)
        
        # Modalità SRT
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("Modalità:"))
        self.srt_mode = QCheckBox("Caller Mode (connetti a server esterno)")
        self.srt_mode.setChecked(True)  # Default: caller per Wyscout
        self.srt_mode.toggled.connect(self.on_mode_changed)
        mode_layout.addWidget(self.srt_mode)
        layout.addLayout(mode_layout)
        
        # Server SRT (per modalità caller)
        server_layout = QHBoxLayout()
        server_layout.addWidget(QLabel("Server SRT:"))
        self.srt_server = QLineEdit()
        self.srt_server.setText("srt://stadium-prod-base.wyscout.com:10080")
        self.srt_server.setPlaceholderText("srt://hostname:port")
        server_layout.addWidget(self.srt_server)
        layout.addLayout(server_layout)
        
        # Porta locale (per modalità listener)
        port_layout = QHBoxLayout()
        port_layout.addWidget(QLabel("Porta locale:"))
        self.srt_port = QSpinBox()
        self.srt_port.setRange(1024, 65535)
        self.srt_port.setValue(8888)
        self.srt_port.setEnabled(False)  # Disabilitata in modalità caller
        port_layout.addWidget(self.srt_port)
        
        port_layout.addWidget(QLabel("Bitrate (kbps):"))
        self.bitrate_spinbox = QSpinBox()
        self.bitrate_spinbox.setRange(500, 20000)
        self.bitrate_spinbox.setValue(2000)
        port_layout.addWidget(self.bitrate_spinbox)
        layout.addLayout(port_layout)
        
    def on_mode_changed(self):
        """Gestisce il cambio di modalità SRT"""
        is_listener = self.listener_radio.isChecked()
        self.listener_group.setVisible(is_listener)
        self.caller_group.setVisible(not is_listener)
        
        # Assicura che solo una modalità sia selezionata
        if self.sender() == self.listener_radio and is_listener:
            self.caller_radio.setChecked(False)
        elif self.sender() == self.caller_radio and self.caller_radio.isChecked():
            self.listener_radio.setChecked(False)
        
    def create_status_group(self):
        """Crea il gruppo indicatori di stato"""
        group = QGroupBox("Status")
        layout = QVBoxLayout(group)
        
        status_layout = QHBoxLayout()
        
        # Status cattura
        self.capture_status = QLabel("Cattura: ⚫ Inattiva")
        status_layout.addWidget(self.capture_status)
        
        # Status streaming
        self.stream_status = QLabel("Stream: ⚫ Inattivo")
        status_layout.addWidget(self.stream_status)
        
        layout.addLayout(status_layout)
        return group
        
    def create_log_group(self):
        """Crea l'area dei log"""
        group = QGroupBox("Log")
        layout = QVBoxLayout(group)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumBlockCount(1000)  # Limita righe
        layout.addWidget(self.log_text)
        
        # Bottone clear log
        clear_btn = QPushButton("Pulisci Log")
        clear_btn.clicked.connect(self.log_text.clear)
        layout.addWidget(clear_btn)
        
        return group
        
    def setup_status(self):
        """Configura aggiornamenti periodici dello status"""
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status_display)
        self.status_timer.start(1000)  # Aggiorna ogni secondo
        
    def on_start_capture(self):
        """Gestisce il click su Avvia Cattura"""
        url = self.url_input.text().strip()
        if not url:
            url = None  # Userà il tab attivo
            
        self.start_capture_signal.emit(url)
        
    def on_stop_capture(self):
        """Gestisce il click su Ferma Cattura"""
        self.stop_capture_signal.emit()
        
    def on_start_stream(self):
        """Gestisce il click su Avvia Stream"""
        config = {
            'mode': 'caller' if self.srt_mode.isChecked() else 'listener',
            'server': self.srt_server.text().strip() if self.srt_mode.isChecked() else None,
            'port': self.srt_port.value(),
            'bitrate': self.bitrate_spinbox.value(),
            'latency': self.latency_spinbox.value(),
            'passphrase': self.passphrase_input.text(),
            'fps': self.fps_spinbox.value()
        }
        
        # Validazione per modalità caller
        if config['mode'] == 'caller' and not config['server']:
            self.show_error("Specifica un server SRT valido per la modalità caller")
            return
            
        self.start_stream_signal.emit(config)
        
    def on_stop_stream(self):
        """Gestisce il click su Ferma Stream"""
        self.stop_stream_signal.emit()
        
    def on_mode_changed(self, is_caller):
        """Gestisce il cambio tra modalità caller/listener"""
        if is_caller:
            # Modalità caller - abilita server, disabilita porta
            self.srt_server.setEnabled(True)
            self.srt_port.setEnabled(False)
        else:
            # Modalità listener - disabilita server, abilita porta
            self.srt_server.setEnabled(False)
            self.srt_port.setEnabled(True)
        
    def update_capture_status(self, status):
        """Aggiorna lo status della cattura"""
        if status == 'active':
            self.capture_status.setText("Cattura: 🟢 Attiva")
            self.start_capture_btn.setEnabled(False)
            self.stop_capture_btn.setEnabled(True)
        elif status == 'inactive':
            self.capture_status.setText("Cattura: ⚫ Inattiva")
            self.start_capture_btn.setEnabled(True)
            self.stop_capture_btn.setEnabled(False)
        elif status == 'error':
            self.capture_status.setText("Cattura: 🔴 Errore")
            self.start_capture_btn.setEnabled(True)
            self.stop_capture_btn.setEnabled(False)
            
    def update_stream_status(self, status):
        """Aggiorna lo status dello streaming"""
        if status == 'active':
            self.stream_status.setText("Stream: 🟢 Attivo")
            self.start_stream_btn.setEnabled(False)
            self.stop_stream_btn.setEnabled(True)
        elif status == 'inactive':
            self.stream_status.setText("Stream: ⚫ Inattivo")
            self.start_stream_btn.setEnabled(True)
            self.stop_stream_btn.setEnabled(False)
        elif status == 'error':
            self.stream_status.setText("Stream: 🔴 Errore")
            self.start_stream_btn.setEnabled(True)
            self.stop_stream_btn.setEnabled(False)
            
    def update_status_display(self):
        """Aggiorna il display generale dello status"""
        # Aggiorna status bar con info generali
        pass
        
    def log_message(self, message):
        """Aggiunge un messaggio al log"""
        self.log_text.append(f"[{QTimer().remainingTime()}] {message}")
        
    def show_error(self, message):
        """Mostra un messaggio di errore"""
        QMessageBox.critical(self, "Errore", message)
        self.log_message(f"ERRORE: {message}")
        
    def show_info(self, message):
        """Mostra un messaggio informativo"""
        QMessageBox.information(self, "Informazione", message)
        self.log_message(f"INFO: {message}")
