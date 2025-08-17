"""
Chrome Capture - Modulo per catturare tab di Chrome in fullscreen
"""

import cv2
import numpy as np
import subprocess
import time
import logging
import os
from PyQt5.QtCore import QObject, pyqtSignal, QThread, QTimer
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import pyautogui
import psutil

logger = logging.getLogger(__name__)

class ChromeCapture(QObject):
    # Segnali
    frame_ready = pyqtSignal(np.ndarray)  # Frame catturato
    status_changed = pyqtSignal(str)  # Cambio stato
    
    def __init__(self):
        super().__init__()
        self.driver = None
        self.capture_thread = None
        self.is_capturing = False
        self.target_url = None
        self.fps = 30
        
    def start_capture(self, url=None, fps=30):
        """Avvia la cattura del tab Chrome"""
        try:
            self.target_url = url
            self.fps = fps
            
            # Configura Chrome
            self.setup_chrome()
            
            # Se specificato un URL, aprilo
            if url:
                self.driver.get(url)
                time.sleep(2)  # Attendi caricamento
                
            # Vai in fullscreen
            self.enter_fullscreen()
            
            # Avvia thread di cattura
            self.start_capture_thread()
            
            self.is_capturing = True
            self.status_changed.emit('active')
            logger.info("Cattura avviata con successo")
            
        except Exception as e:
            logger.error(f"Errore avvio cattura: {e}")
            self.status_changed.emit('error')
            raise
            
    def setup_chrome(self):
        """Configura il browser Chromium/Chrome"""
        chrome_options = Options()
        
        # Opzioni per Docker/headless environment
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--remote-debugging-port=9222')
        chrome_options.add_argument('--disable-web-security')
        chrome_options.add_argument('--disable-features=VizDisplayCompositor')
        
        # Abilita cattura audio/video
        chrome_options.add_argument('--use-fake-ui-for-media-stream')
        chrome_options.add_argument('--allow-running-insecure-content')
        chrome_options.add_argument('--autoplay-policy=no-user-gesture-required')
        
        # Dimensioni finestra
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--start-maximized')
        
        # Rileva quale browser è disponibile
        chrome_binary = None
        for binary in ['/usr/bin/chromium-browser', '/usr/bin/chromium', '/usr/bin/google-chrome']:
            if os.path.exists(binary):
                chrome_binary = binary
                break
                
        if chrome_binary:
            chrome_options.binary_location = chrome_binary
            logger.info(f"Usando browser: {chrome_binary}")
        else:
            logger.warning("Nessun browser Chrome/Chromium trovato, usando default")
        
        # Avvia il browser
        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.maximize_window()
        
    def enter_fullscreen(self):
        """Porta Chrome in modalità fullscreen"""
        try:
            # Usa F11 per fullscreen
            self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.F11)
            time.sleep(1)
            logger.info("Modalità fullscreen attivata")
        except Exception as e:
            logger.warning(f"Impossibile attivare fullscreen: {e}")
            
    def start_capture_thread(self):
        """Avvia il thread di cattura schermo"""
        self.capture_thread = CaptureThread(self.fps)
        self.capture_thread.frame_captured.connect(self.frame_ready.emit)
        self.capture_thread.start()
        
    def stop_capture(self):
        """Ferma la cattura"""
        try:
            self.is_capturing = False
            
            # Ferma thread di cattura
            if self.capture_thread and self.capture_thread.isRunning():
                self.capture_thread.stop()
                self.capture_thread.wait()
                
            # Chiudi Chrome
            if self.driver:
                self.driver.quit()
                self.driver = None
                
            self.status_changed.emit('inactive')
            logger.info("Cattura fermata")
            
        except Exception as e:
            logger.error(f"Errore stop cattura: {e}")
            
    def get_chrome_window_info(self):
        """Ottieni informazioni sulla finestra Chrome"""
        try:
            # Trova processo Chrome
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                if 'chrome' in proc.info['name'].lower():
                    return proc.info
        except Exception as e:
            logger.error(f"Errore ricerca finestra Chrome: {e}")
        return None

class CaptureThread(QThread):
    frame_captured = pyqtSignal(np.ndarray)
    
    def __init__(self, fps=30):
        super().__init__()
        self.fps = fps
        self.is_running = False
        
    def run(self):
        """Loop principale di cattura"""
        self.is_running = True
        frame_time = 1.0 / self.fps
        
        logger.info(f"Avvio cattura a {self.fps} FPS")
        
        while self.is_running:
            try:
                start_time = time.time()
                
                # Cattura schermo
                screenshot = pyautogui.screenshot()
                
                # Converti in array numpy
                frame = np.array(screenshot)
                frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                
                # Emetti frame
                self.frame_captured.emit(frame)
                
                # Controlla timing
                elapsed = time.time() - start_time
                sleep_time = max(0, frame_time - elapsed)
                
                if sleep_time > 0:
                    time.sleep(sleep_time)
                    
            except Exception as e:
                logger.error(f"Errore cattura frame: {e}")
                break
                
        logger.info("Thread cattura terminato")
        
    def stop(self):
        """Ferma il thread"""
        self.is_running = False
