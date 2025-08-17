"""
SRT Streamer - Modulo per streaming SRT usando GStreamer
"""

import subprocess
import threading
import time
import logging
import numpy as np
from PyQt5.QtCore import QObject, pyqtSignal
import cv2

logger = logging.getLogger(__name__)

class SRTStreamer(QObject):
    # Segnali
    status_changed = pyqtSignal(str)  # Cambio stato
    
    def __init__(self):
        super().__init__()
        self.gst_process = None
        self.is_streaming = False
        self.config = {}
        self.frame_queue = []
        self.max_queue_size = 30  # Buffer massimo
        
    def start_stream(self, config):
        """Avvia lo streaming SRT"""
        try:
            self.config = config
            self.is_streaming = True
            
            # Crea pipeline GStreamer
            self.create_gstreamer_pipeline()
            
            self.status_changed.emit('active')
            logger.info(f"Streaming SRT avviato sulla porta {config['port']}")
            
        except Exception as e:
            logger.error(f"Errore avvio streaming: {e}")
            self.status_changed.emit('error')
            raise
            
    def create_gstreamer_pipeline(self):
        """Crea la pipeline GStreamer per SRT"""
        mode = self.config.get('mode', 'listener')
        server = self.config.get('server', '')
        port = self.config.get('port', 8888)
        bitrate = self.config.get('bitrate', 2000)
        fps = self.config.get('fps', 30)
        latency = self.config.get('latency', 200)
        passphrase = self.config.get('passphrase', '')
        
        # Pipeline GStreamer base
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
            
            # Encoding H.264 ottimizzato per streaming
            '!', 'x264enc',
            'bitrate={}'.format(bitrate),
            'tune=zerolatency',
            'speed-preset=ultrafast',
            'key-int-max={}'.format(fps * 2),
            'bframes=0',  # No B-frames per latenza minima
            'ref=1',      # Un solo frame di riferimento
            
            # Muxing in MPEG-TS
            '!', 'mpegtsmux',
        ]
        
        # Configurazione SRT basata sulla modalità
        if mode == 'caller':
            # Modalità caller - connetti a server esterno
            if not server:
                raise ValueError("Server SRT richiesto per modalità caller")
                
            srt_uri = server
            if '?' not in srt_uri:
                srt_uri += '?'
            else:
                srt_uri += '&'
            srt_uri += f'mode=caller&latency={latency}'
            
            if passphrase:
                srt_uri += f'&passphrase={passphrase}'
                
            pipeline.extend(['!', 'srtsink', f'uri={srt_uri}'])
            
        else:
            # Modalità listener - server locale
            srt_uri = f'srt://:{port}?mode=listener&latency={latency}'
            
            if passphrase:
                srt_uri += f'&passphrase={passphrase}'
                
            pipeline.extend(['!', 'srtsink', f'uri={srt_uri}'])
            
        logger.info(f"Pipeline GStreamer ({mode}): {' '.join(pipeline)}")
        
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
                    self.status_changed.emit('error')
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
            if self.gst_process and self.gst_process.poll() is not None:
                self.status_changed.emit('error')
                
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
                
            self.status_changed.emit('inactive')
            logger.info("Streaming fermato")
            
        except Exception as e:
            logger.error(f"Errore stop streaming: {e}")
            
    def get_stream_stats(self):
        """Ottieni statistiche dello streaming"""
        if not self.is_streaming:
            return None
            
        # TODO: Implementa raccolta statistiche da GStreamer
        stats = {
            'is_active': self.is_streaming,
            'mode': self.config.get('mode', 'listener'),
            'bitrate': self.config.get('bitrate', 0),
        }
        
        if self.config.get('mode') == 'caller':
            stats['server'] = self.config.get('server', '')
        else:
            stats['port'] = self.config.get('port', 0)
            
        return stats
