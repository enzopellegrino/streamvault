"""
Chrome Capture - Versione headless senza PyQt5
"""

import cv2
import numpy as np
import subprocess
import time
import logging
import os
import threading
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import psutil

logger = logging.getLogger(__name__)

class ChromeCaptureHeadless:
    def __init__(self):
        self.driver = None
        self.capture_thread = None
        self.is_capturing = False
        self.target_url = None
        self.fps = 30
        self.frame_callback = None
        
    def set_frame_callback(self, callback):
        """Imposta callback per frame catturati"""
        self.frame_callback = callback
        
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
                time.sleep(3)  # Attendi caricamento
                
            # Vai in fullscreen
            self.enter_fullscreen()
            
            # Avvia thread di cattura
            self.start_capture_thread()
            
            self.is_capturing = True
            logger.info("Cattura avviata con successo")
            return True
            
        except Exception as e:
            logger.error(f"Errore avvio cattura: {e}")
            return False
            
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
        self.capture_thread = threading.Thread(target=self.capture_loop)
        self.capture_thread.daemon = True
        self.capture_thread.start()
        
    def capture_loop(self):
        """Loop principale di cattura"""
        frame_time = 1.0 / self.fps
        logger.info(f"Avvio cattura a {self.fps} FPS")
        
        while self.is_capturing:
            try:
                start_time = time.time()
                
                # Cattura screenshot del browser
                screenshot = self.driver.get_screenshot_as_png()
                
                # Converti in array numpy
                nparr = np.frombuffer(screenshot, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                # Ridimensiona se necessario
                if frame.shape[:2] != (1080, 1920):
                    frame = cv2.resize(frame, (1920, 1080))
                
                # Chiama callback se impostato
                if self.frame_callback:
                    self.frame_callback(frame)
                
                # Controlla timing
                elapsed = time.time() - start_time
                sleep_time = max(0, frame_time - elapsed)
                
                if sleep_time > 0:
                    time.sleep(sleep_time)
                    
            except Exception as e:
                logger.error(f"Errore cattura frame: {e}")
                break
                
        logger.info("Thread cattura terminato")
        
    def stop_capture(self):
        """Ferma la cattura"""
        try:
            self.is_capturing = False
            
            # Aspetta che il thread finisca
            if self.capture_thread and self.capture_thread.is_alive():
                self.capture_thread.join(timeout=5)
                
            # Chiudi Chrome
            if self.driver:
                self.driver.quit()
                self.driver = None
                
            logger.info("Cattura fermata")
            return True
            
        except Exception as e:
            logger.error(f"Errore stop cattura: {e}")
            return False
