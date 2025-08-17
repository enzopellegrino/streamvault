#!/usr/bin/env python3
"""
StreamVault Solo Video - Cattura schermo Firefox senza audio
Versione semplificata che cattura solo video dal display VNC
"""

import os
import sys
import logging
import signal
import time
import threading
import json
import subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler

# Crea directory logs se non esiste
os.makedirs('/app/logs', exist_ok=True)

# Configura logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/app/logs/streamvault.log', mode='a'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class VideoStreamer:
    def __init__(self):
        self.gst_process = None
        self.is_streaming = False
        self.srt_url = 'srt://direct-prod-base.wyscout.com:10080'
        
    def start_stream(self, srt_url=None):
        """Avvia streaming Video SRT"""
        try:
            if srt_url:
                self.srt_url = srt_url
                
            # Pipeline GStreamer solo video da VNC display
            pipeline = [
                'gst-launch-1.0', '-v',
                
                # Video: cattura da display VNC
                'ximagesrc', 'display-name=:99', 'use-damage=false',
                '!', 'video/x-raw,framerate=30/1',
                '!', 'videoscale',
                '!', 'video/x-raw,width=1920,height=1080',
                '!', 'videoconvert',
                '!', 'x264enc', 
                'bitrate=2000', 'tune=zerolatency', 'speed-preset=ultrafast',
                '!', 'mpegtsmux',
                '!', 'srtsink', 
                f'uri={self.srt_url}?mode=caller&latency=200'
            ]
            
            logger.info(f"Avvio stream Video SRT verso: {self.srt_url}")
            logger.info("Pipeline GStreamer: " + " ".join(pipeline))
            
            self.gst_process = subprocess.Popen(
                pipeline,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=dict(os.environ, DISPLAY=':99')
            )
            
            self.is_streaming = True
            logger.info("Stream Video SRT avviato")
            
            # Thread per monitorare output
            def monitor_gstreamer():
                while self.is_streaming:
                    try:
                        if self.gst_process.poll() is not None:
                            stdout, stderr = self.gst_process.communicate()
                            if stderr:
                                logger.error(f"GStreamer stderr: {stderr.decode()}")
                            break
                        time.sleep(1)
                    except Exception as e:
                        logger.error(f"Errore monitoring GStreamer: {e}")
                        break
                        
            threading.Thread(target=monitor_gstreamer, daemon=True).start()
            
            return True
            
        except Exception as e:
            logger.error(f"Errore avvio stream Video: {e}")
            return False
                
    def stop_stream(self):
        """Ferma streaming"""
        try:
            self.is_streaming = False
            if self.gst_process:
                try:
                    self.gst_process.terminate()
                    self.gst_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.gst_process.kill()
                self.gst_process = None
            logger.info("Stream Video fermato")
            return True
        except Exception as e:
            logger.error(f"Errore stop stream: {e}")
            return False

class StreamVaultVideo:
    def __init__(self):
        self.streamer = VideoStreamer()
        self.capture_active = False
        self.stream_active = False
        
    def start_capture_stream(self, srt_url=None):
        """Avvia cattura e streaming"""
        try:
            if self.stream_active:
                logger.warning("Stream già attivo")
                return True
                
            # Controlla VNC display
            if not self.check_vnc_display():
                logger.error("Display VNC :99 non disponibile")
                return False
                
            # Avvia streaming
            if self.streamer.start_stream(srt_url):
                self.stream_active = True
                self.capture_active = True
                logger.info("✅ Cattura e streaming Video avviati")
                return True
            else:
                logger.error("❌ Errore avvio streaming")
                return False
                
        except Exception as e:
            logger.error(f"Errore start capture/stream: {e}")
            return False
            
    def stop_capture_stream(self):
        """Ferma cattura e streaming"""
        try:
            if self.streamer.stop_stream():
                self.stream_active = False
                self.capture_active = False
                logger.info("✅ Cattura e streaming fermati")
                return True
            else:
                return False
        except Exception as e:
            logger.error(f"Errore stop capture/stream: {e}")
            return False
            
    def check_vnc_display(self):
        """Controlla se display VNC è disponibile"""
        try:
            result = subprocess.run(
                ['xdpyinfo', '-display', ':99'], 
                capture_output=True, 
                timeout=5
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Errore check VNC display: {e}")
            return False
            
    def get_status(self):
        """Ottieni status sistema"""
        return {
            'capture_active': self.capture_active,
            'stream_active': self.stream_active,
            'srt_url': self.streamer.srt_url,
            'vnc_display': self.check_vnc_display()
        }
        
    def cleanup(self):
        """Pulizia risorse"""
        try:
            self.stop_capture_stream()
            logger.info("Cleanup completato")
        except Exception as e:
            logger.error(f"Errore cleanup: {e}")

class SimpleHTTPHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        """Gestisce richieste GET"""
        try:
            if self.path == '/':
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(self.get_main_page().encode())
                
            elif self.path == '/status':
                status = self.server.streamvault.get_status()
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(status).encode())
                
            else:
                self.send_error(404)
                
        except Exception as e:
            logger.error(f"Errore GET {self.path}: {e}")
            self.send_error(500)
            
    def do_POST(self):
        """Gestisce richieste POST"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode())
            
            if self.path == '/start':
                srt_url = data.get('srt_url')
                success = self.server.streamvault.start_capture_stream(srt_url)
                
            elif self.path == '/stop':
                success = self.server.streamvault.stop_capture_stream()
                
            else:
                self.send_error(404)
                return
                
            # Risposta
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'success': success}).encode())
            
        except Exception as e:
            logger.error(f"Errore POST {self.path}: {e}")
            self.send_error(500)
            
    def get_main_page(self):
        """Pagina principale"""
        return """
<!DOCTYPE html>
<html>
<head>
    <title>StreamVault Video - Firefox Solo Video</title>
    <meta charset="utf-8">
    <style>
        body { font-family: Arial; margin: 20px; background: #f5f5f5; }
        .container { max-width: 800px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; }
        .header { text-align: center; color: #333; }
        .status { background: #e8f4f8; padding: 15px; border-radius: 5px; margin: 20px 0; }
        .controls { margin: 20px 0; }
        button { background: #007acc; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; }
        button:hover { background: #005a99; }
        button:disabled { background: #ccc; cursor: not-allowed; }
        input[type="text"] { width: 100%; padding: 8px; margin: 5px 0; border: 1px solid #ddd; border-radius: 3px; }
        .info { background: #f0f8f0; padding: 10px; border-radius: 5px; margin: 10px 0; }
        .warning { background: #fff3cd; padding: 10px; border-radius: 5px; margin: 10px 0; border-left: 4px solid #ffc107; }
    </style>
</head>
<body>
    <div class="container">
        <h1 class="header">📹 StreamVault Video - Firefox Solo Video</h1>
        
        <div class="warning">
            <strong>⚠️ Modalità Solo Video:</strong> Questa versione trasmette solo il video senza audio. L'audio verrà aggiunto in una versione successiva.
        </div>
        
        <div class="info">
            <strong>📺 VNC Firefox:</strong> <a href="http://localhost:5904" target="_blank">localhost:5904</a> (password: secret)<br>
            <strong>🌐 ESPN:</strong> Auto-caricato nel browser Firefox<br>
            <strong>📹 Video:</strong> Cattura diretta dal display Firefox VNC
        </div>
        
        <div class="status" id="status">
            <strong>📊 Caricamento status...</strong>
        </div>
        
        <div class="controls">
            <label><strong>🎯 Server SRT Wyscout:</strong></label>
            <input type="text" id="srtUrl" value="srt://direct-prod-base.wyscout.com:10080" placeholder="srt://server:porta">
            
            <br><br>
            <button onclick="startStream()">🚀 Avvia Video Stream</button>
            <button onclick="stopStream()">🛑 Ferma Stream</button>
        </div>
        
        <div class="info">
            <strong>ℹ️ Istruzioni:</strong><br>
            1. Apri VNC su <a href="http://localhost:5904" target="_blank">localhost:5904</a><br>
            2. Controlla che ESPN sia caricato nel Firefox<br>
            3. Clicca "Avvia Video Stream" per iniziare streaming solo video<br>
            4. La trasmissione sarà senza audio per ora
        </div>
    </div>
    
    <script>
        function startStream() {
            const srtUrl = document.getElementById('srtUrl').value;
            fetch('/start', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({srt_url: srtUrl})
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('✅ Video Stream avviato!');
                } else {
                    alert('❌ Errore avvio stream');
                }
                updateStatus();
            });
        }
        
        function stopStream() {
            fetch('/stop', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({})
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    alert('✅ Stream fermato!');
                } else {
                    alert('❌ Errore stop stream');
                }
                updateStatus();
            });
        }
        
        function updateStatus() {
            fetch('/status')
            .then(response => response.json())
            .then(response => {
                const statusDiv = document.getElementById('status');
                statusDiv.innerHTML = 
                    '<strong>📊 Status Sistema:</strong><br>' +
                    'VNC Display: ' + (response.vnc_display ? '🟢 Disponibile' : '🔴 Non disponibile') + '<br>' +
                    'Video Stream: ' + (response.stream_active ? '🟢 Attivo' : '⚫ Inattivo') + '<br>' +
                    'Destinazione: ' + response.srt_url;
            });
        }
        
        // Auto-update ogni 5 secondi
        setInterval(updateStatus, 5000);
        updateStatus();
    </script>
</body>
</html>
        """
        
    def log_message(self, format, *args):
        """Silenzia log HTTP"""
        pass

def main():
    # Crea directory logs
    os.makedirs('/app/logs', exist_ok=True)
    
    logger.info("🚀 Avvio StreamVault Video - Firefox Solo Video")
    
    # Test dipendenze
    deps_ok = True
    
    # Test GStreamer
    try:
        result = subprocess.run(['gst-launch-1.0', '--version'], capture_output=True)
        if result.returncode == 0:
            logger.info("✅ GStreamer disponibile")
        else:
            logger.error("❌ GStreamer non funziona")
            deps_ok = False
    except Exception as e:
        logger.error(f"❌ Errore GStreamer: {e}")
        deps_ok = False
    
    # Test X11
    try:
        result = subprocess.run(['xdpyinfo', '-display', ':99'], capture_output=True, timeout=5)
        if result.returncode == 0:
            logger.info("✅ Display VNC :99 disponibile")
        else:
            logger.error("❌ Display VNC :99 non disponibile")
            deps_ok = False
    except Exception as e:
        logger.error(f"❌ Errore display VNC: {e}")
        deps_ok = False
    
    if not deps_ok:
        logger.error("❌ Dipendenze mancanti, continuo comunque...")
    
    # Avvia applicazione
    streamvault = StreamVaultVideo()
    
    # Configura server HTTP
    server = HTTPServer(('', 8080), WebHandler)
    server.streamvault = streamvault
    
    logger.info("🌐 Server HTTP avviato su porta 8080")
    logger.info("📱 Pannello controllo: http://localhost:8080")
    logger.info("🖥️ Firefox VNC: http://localhost:5904 (password: secret)")
    logger.info("📹 Pronto per Video streaming verso Wyscout!")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("🛑 Interruzione manuale")
    finally:
        streamvault.cleanup()
        server.server_close()
        logger.info("👋 Chiusura completata")

if __name__ == "__main__":
    sys.exit(main())
