#!/usr/bin/env python3
"""
StreamVault - Chrome Tab Capture & SRT Streaming Application
Main application entry point
"""

import sys
import os
import logging
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import signal

# Aggiungi il percorso src al Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from ui.main_window import MainWindow
from capture.chrome_capture import ChromeCapture
from streaming.srt_streamer import SRTStreamer

        # Configura logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('streamvault.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class StreamVaultApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.main_window = MainWindow()
        self.chrome_capture = ChromeCapture()
        self.srt_streamer = SRTStreamer()
        
        # Connetti i segnali
        self.setup_connections()
        
        # Gestione chiusura pulita
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        # Timer per permettere gestione segnali
        self.timer = QTimer()
        self.timer.timeout.connect(lambda: None)
        self.timer.start(100)
        
    def setup_connections(self):
        """Configura le connessioni tra i componenti"""
        # Connetti bottoni della UI
        self.main_window.start_capture_signal.connect(self.start_capture)
        self.main_window.stop_capture_signal.connect(self.stop_capture)
        self.main_window.start_stream_signal.connect(self.start_stream)
        self.main_window.stop_stream_signal.connect(self.stop_stream)
        
        # Connetti aggiornamenti di stato
        self.chrome_capture.frame_ready.connect(self.srt_streamer.send_frame)
        self.chrome_capture.status_changed.connect(self.main_window.update_capture_status)
        self.srt_streamer.status_changed.connect(self.main_window.update_stream_status)
        
    def start_capture(self, tab_url=None):
        """Avvia la cattura del tab Chrome"""
        try:
            logger.info(f"Avvio cattura per URL: {tab_url}")
            self.chrome_capture.start_capture(tab_url)
        except Exception as e:
            logger.error(f"Errore avvio cattura: {e}")
            self.main_window.show_error(f"Errore avvio cattura: {e}")
            
    def stop_capture(self):
        """Ferma la cattura"""
        try:
            logger.info("Fermo cattura")
            self.chrome_capture.stop_capture()
        except Exception as e:
            logger.error(f"Errore stop cattura: {e}")
            
    def start_stream(self, srt_config):
        """Avvia streaming SRT"""
        try:
            logger.info(f"Avvio stream SRT: {srt_config}")
            self.srt_streamer.start_stream(srt_config)
        except Exception as e:
            logger.error(f"Errore avvio stream: {e}")
            self.main_window.show_error(f"Errore avvio stream: {e}")
            
    def stop_stream(self):
        """Ferma streaming"""
        try:
            logger.info("Fermo stream")
            self.srt_streamer.stop_stream()
        except Exception as e:
            logger.error(f"Errore stop stream: {e}")
            
    def signal_handler(self, signum, frame):
        """Gestisce i segnali di sistema per chiusura pulita"""
        logger.info(f"Ricevuto segnale {signum}, chiudo applicazione...")
        self.cleanup()
        sys.exit(0)
        
    def cleanup(self):
        """Pulizia risorse prima della chiusura"""
        logger.info("Pulizia risorse...")
        self.stop_capture()
        self.stop_stream()
        
    def run(self):
        """Avvia l'applicazione"""
        logger.info("Avvio StreamVault")
        self.main_window.show()
        return self.app.exec_()

if __name__ == "__main__":
    app = StreamVaultApp()
    sys.exit(app.run())
