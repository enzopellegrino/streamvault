"""
SRT Streamer - Versione headless senza PyQt5
"""

import subprocess
import threading
import time
import logging
import numpy as np
import cv2

logger = logging.getLogger(__name__)

class SRTStreamerHeadless:
    def __init__(self):
        self.gst_process = None
        self.is_streaming = False
        self.config = {}
        
    def start_stream(self, config):
        """Avvia lo streaming SRT"""
        try:
            self.config = config
            self.is_streaming = True
            
            # Crea pipeline GStreamer
            self.create_gstreamer_pipeline()
            
            logger.info(f"Streaming SRT avviato: {config}")
            return True
            
        except Exception as e:
            logger.error(f"Errore avvio streaming: {e}")
            return False
            
    def create_gstreamer_pipeline(self):
        """Crea la pipeline GStreamer per SRT"""
        srt_url = self.config.get('srt_url', 'srt://localhost:8888')
        mode = self.config.get('mode', 'listener')
        bitrate = self.config.get('bitrate', 2000)
        fps = self.config.get('fps', 30)
        latency = self.config.get('latency', 200)
        passphrase = self.config.get('passphrase', '')
        
        # Pipeline GStreamer per SRT
        pipeline = [
            'gst-launch-1.0',
            '-v',
            # Input da stdin (raw video)
            'fdsrc', 'fd=0',
            '!', 'rawvideoparse',
            'width=1920',
            'height=1080',
            'format=bgr',
            'framerate={}/1'.format(fps),
            
            # Conversione colore
            '!', 'videoconvert',
            
            # Encoding H.264
            '!', 'x264enc',
            'bitrate={}'.format(bitrate),
            'tune=zerolatency',
            'speed-preset=ultrafast',
            'key-int-max={}'.format(fps * 2),
            
            # Muxing in MPEG-TS
            '!', 'mpegtsmux',
            
            # Output SRT
            '!', 'srtsink',
            'uri={}?mode={}&latency={}'.format(srt_url, mode, latency)
        ]
        
        # Aggiungi passphrase se specificata
        if passphrase:
            pipeline[-1] += '&passphrase={}'.format(passphrase)
            
        logger.info(f"Pipeline GStreamer: {' '.join(pipeline)}")
        
        # Avvia processo
        self.gst_process = subprocess.Popen(
            pipeline,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        # Avvia thread di monitoraggio
        self.monitor_thread = threading.Thread(target=self.monitor_process)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        
    def monitor_process(self):
        """Monitora il processo GStreamer"""
        while self.is_streaming and self.gst_process:
            try:
                # Controlla se il processo è ancora vivo
                if self.gst_process.poll() is not None:
                    logger.error("Processo GStreamer terminato inaspettatamente")
                    break
                    
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Errore monitoraggio processo: {e}")
                break
                
    def send_frame(self, frame):
        """Invia un frame al pipeline GStreamer"""
        if not self.is_streaming or not self.gst_process:
            return
            
        try:
            # Ridimensiona frame se necessario
            if frame.shape[:2] != (1080, 1920):
                frame = cv2.resize(frame, (1920, 1080))
                
            # Converte in bytes
            frame_bytes = frame.tobytes()
            
            # Invia al processo GStreamer
            self.gst_process.stdin.write(frame_bytes)
            self.gst_process.stdin.flush()
            
        except Exception as e:
            logger.error(f"Errore invio frame: {e}")
                
    def stop_stream(self):
        """Ferma lo streaming"""
        try:
            self.is_streaming = False
            
            if self.gst_process:
                try:
                    # Chiudi stdin
                    if self.gst_process.stdin:
                        self.gst_process.stdin.close()
                        
                    # Termina processo
                    self.gst_process.terminate()
                    
                    # Aspetta terminazione
                    try:
                        self.gst_process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        self.gst_process.kill()
                        
                except Exception as e:
                    logger.error(f"Errore chiusura processo: {e}")
                    
                self.gst_process = None
                
            logger.info("Streaming fermato")
            return True
            
        except Exception as e:
            logger.error(f"Errore stop streaming: {e}")
            return False
