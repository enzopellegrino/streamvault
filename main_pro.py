#!/usr/bin/env python3
"""
StreamVault Pro - Professional VPN Streaming Control
Advanced interface with IP monitoring and professional design
"""

import os
import subprocess
import time
import threading
import logging
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ConfigManager:
    """Persistent configuration management"""
    
    def __init__(self, config_file="/app/data/config.json"):
        self.config_file = config_file
        self.config = {}
        self.load_config()
    
    def load_config(self):
        """Load configuration from file"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    self.config = json.load(f)
                logger.info("✅ Configuration loaded from file")
            else:
                self.config = self.get_default_config()
                self.save_config()
                logger.info("📁 New configuration created")
        except Exception as e:
            logger.error(f"Configuration load error: {e}")
            self.config = self.get_default_config()
    
    def get_default_config(self):
        """Default configuration"""
        return {
            "nordvpn": {
                "token": "",
                "auto_login": False,
                "default_country": "United_States",
                "killswitch": True,
                "routing": True
            },
            "streamvault": {
                "auto_start_vpn": False,
                "default_srt_url": "srt://direct-prod-base.wyscout.com:10080"
            },
            "servers": {
                "prod-base": {
                    "name": "Production Base",
                    "url": "srt://direct-prod-base.wyscout.com",
                    "channels": {
                        "10080": "ch0",
                        "10081": "ch1", 
                        "10082": "ch2",
                        "10083": "ch3"
                    }
                },
                "staging": {
                    "name": "Staging Server",
                    "url": "srt://staging.wyscout.com",
                    "channels": {
                        "10080": "ch0",
                        "10081": "ch1"
                    }
                }
            },
            "quick_links": [
                {"name": "ESPN", "url": "https://espn.com"},
                {"name": "CNN", "url": "https://cnn.com"},
                {"name": "YouTube", "url": "https://youtube.com"},
                {"name": "Netflix", "url": "https://netflix.com"},
                {"name": "Twitch", "url": "https://twitch.tv"},
                {"name": "Wyscout", "url": "https://wyscout.com"}
            ],
            "last_used": {
                "vpn_country": "United_States",
                "srt_url": "",
                "server": "prod-base",
                "channel": "10080"
            }
        }
    
    def save_config(self):
        """Salva la configurazione su file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
            logger.info("💾 Configurazione salvata")
        except Exception as e:
            logger.error(f"Errore salvataggio configurazione: {e}")
    
    def get(self, key_path, default=None):
        """Ottieni valore dalla configurazione usando dot notation"""
        keys = key_path.split('.')
        value = self.config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value
    
    def set(self, key_path, value):
        """Imposta valore nella configurazione usando dot notation"""
        keys = key_path.split('.')
        config = self.config
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value
        self.save_config()
    
    def has_vpn_token(self):
        """Verifica se c'è un token VPN salvato"""
        token = self.get("nordvpn.token", "")
        return bool(token and len(token) > 10)

class NordVPNManager:
    """Gestione NordVPN con configurazione persistente"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.is_connected = False
        self.current_location = ""
        self.start_nordvpn_daemon()
    
    def start_nordvpn_daemon(self):
        """Start NordVPN daemon"""
        try:
            # Try with systemctl first
            result = subprocess.run(['systemctl', 'start', 'nordvpnd'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                logger.info("✅ NordVPN daemon started with systemctl")
                return
        except:
            pass
            
        try:
            # Fallback with init.d
            result = subprocess.run(['/etc/init.d/nordvpn', 'start'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                logger.info("✅ NordVPN daemon started with init.d")
                return
        except:
            pass
            
        try:
            # Last attempt: start nordvpnd directly
            subprocess.Popen(['nordvpnd'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)  # Wait for startup
            logger.info("✅ NordVPN daemon started directly")
        except Exception as e:
            logger.error(f"❌ Failed to start NordVPN daemon: {e}")
    
    def ensure_daemon_running(self):
        """Check if daemon is running, restart if needed"""
        try:
            # Quick test
            result = subprocess.run(['nordvpn', 'status'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                logger.info("✅ NordVPN daemon is active")
                return True
        except Exception as e:
            logger.warning(f"Daemon test error: {e}")
        
        # If we get here, daemon is not responding
        logger.warning("🔄 NordVPN daemon not active, restarting...")
        try:
            self.start_nordvpn_daemon()
            time.sleep(3)  # Wait for startup
            
            # Verify it's running
            result = subprocess.run(['nordvpn', 'status'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                logger.info("✅ NordVPN daemon restarted successfully")
                return True
            else:
                logger.error("❌ Daemon not responding after restart")
                return False
        except Exception as e:
            logger.error(f"❌ Daemon restart error: {e}")
            return False
    
    def login_with_token(self, token):
        """Login using token with persist"""
        try:
            # Ensure daemon is running
            self.ensure_daemon_running()
            
            # Validate token
            if not token or len(token) < 10:
                return False, "Invalid token"
            
            logger.info(f"🔑 Attempting login with token: {token[:10]}...")
            
            # Use --persist-token to save the token
            # Send "n" to refuse data collection and avoid interactive prompt
            result = subprocess.run(
                ['nordvpn', 'login', '--token', token, '--persist-token'],
                input="n\n",  # Automatically refuse data collection
                capture_output=True, text=True, timeout=60  # Increased timeout
            )
            
            logger.info(f"Login returncode: {result.returncode}")
            logger.info(f"Login stdout: {result.stdout}")
            logger.info(f"Login stderr: {result.stderr}")
            
            if result.returncode == 0:
                self.config.set("nordvpn.token", token)
                self.config.set("nordvpn.auto_login", True)
                
                # Configure firewall and lan-discovery
                subprocess.run(['nordvpn', 'set', 'firewall', 'off'], capture_output=True)
                subprocess.run(['nordvpn', 'set', 'lan-discovery', 'on'], capture_output=True)
                
                logger.info("✅ NordVPN login completed with persist-token")
                return True, "Login successful with persistent token"
            else:
                error_msg = result.stderr.strip() if result.stderr else result.stdout.strip()
                logger.error(f"Login error: {error_msg}")
                return False, f"Login failed: {error_msg}"
                
        except subprocess.TimeoutExpired:
            logger.error("Login timeout")
            return False, "Login timeout"
        except Exception as e:
            logger.error(f"Login error: {e}")
            return False, f"Login error: {str(e)}"
    
    def connect_vpn_complete(self, country=None):
        """Complete VPN connection for container"""
        try:
            # Ensure daemon is running
            self.ensure_daemon_running()
            
            # Connection command
            if country:
                cmd = ['nordvpn', 'connect', country]
                self.config.set("last_used.vpn_country", country)
            else:
                cmd = ['nordvpn', 'connect']
            
            logger.info(f"🔗 VPN connection: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                self.is_connected = True
                # Extract location from output
                if "Connected to" in result.stdout:
                    self.current_location = result.stdout.split("Connected to")[1].strip().split()[0]
                logger.info("✅ VPN connected")
                return True, "VPN connected successfully"
            else:
                logger.error(f"Connection error: {result.stderr}")
                return False, f"Connection failed: {result.stderr}"
                
        except subprocess.TimeoutExpired:
            return False, "Connection timeout"
        except Exception as e:
            logger.error(f"Connection error: {e}")
            return False, f"Connection error: {str(e)}"
    
    def disconnect_vpn(self):
        """VPN disconnection"""
        try:
            result = subprocess.run(['nordvpn', 'disconnect'], capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                self.is_connected = False
                self.current_location = ""
                logger.info("✅ VPN disconnected")
                return True, "VPN disconnected"
            else:
                return False, f"Disconnect failed: {result.stderr}"
                
        except Exception as e:
            logger.error(f"Disconnect error: {e}")
            return False, f"Disconnect error: {str(e)}"
    
    def logout_preserve_token(self):
        """Logout preserving token for future use"""
        try:
            result = subprocess.run(['nordvpn', 'logout', '--persist-token'], capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                self.is_connected = False
                self.current_location = ""
                logger.info("✅ VPN logged out with token preservation")
                return True, "Logged out (token preserved)"
            else:
                return False, f"Logout failed: {result.stderr}"
                
        except Exception as e:
            logger.error(f"Logout error: {e}")
            return False, f"Logout error: {str(e)}"
    
    def get_status(self):
        """Get detailed VPN status"""
        try:
            # Ensure daemon is running
            self.ensure_daemon_running()
            
            result = subprocess.run(['nordvpn', 'status'], capture_output=True, text=True, timeout=10)
            
            if "Connected" in result.stdout:
                # Parse detailed info from nordvpn status
                lines = result.stdout.split('\n')
                status_info = {}
                
                for line in lines:
                    line = line.strip()
                    if "Server:" in line:
                        status_info['server'] = line.split("Server:")[1].strip()
                    elif "Hostname:" in line:
                        status_info['hostname'] = line.split("Hostname:")[1].strip()
                    elif "IP:" in line:
                        status_info['ip'] = line.split("IP:")[1].strip()
                    elif "Country:" in line:
                        status_info['country'] = line.split("Country:")[1].strip()
                    elif "City:" in line:
                        status_info['city'] = line.split("City:")[1].strip()
                    elif "Current technology:" in line:
                        status_info['technology'] = line.split("Current technology:")[1].strip()
                    elif "Current protocol:" in line:
                        status_info['protocol'] = line.split("Current protocol:")[1].strip()
                    elif "Transfer:" in line:
                        status_info['transfer'] = line.split("Transfer:")[1].strip()
                    elif "Uptime:" in line:
                        status_info['uptime'] = line.split("Uptime:")[1].strip()
                
                location = status_info.get('country', 'Unknown')
                self.is_connected = True
                self.current_location = location
                self.status_details = status_info
                return True, True, location, status_info
            else:
                self.is_connected = False
                self.current_location = ""
                self.status_details = {}
                return True, False, "", {}
                
        except Exception as e:
            logger.error(f"Status error: {e}")
            return False, False, "", {}

class AVStreamer:
    """Gestore streaming audio/video"""
    
    def __init__(self):
        self.gst_process = None
        self.is_streaming = False
        self.srt_url = 'srt://direct-prod-base.wyscout.com:10080'
    
    def start_stream(self, srt_url=None):
        """Avvia streaming video"""
        try:
            if srt_url:
                self.srt_url = srt_url
            
            pipeline = [
                'gst-launch-1.0', '-v',
                'ximagesrc', 'display-name=:99', 'use-damage=false', 'show-pointer=false',
                '!', 'video/x-raw,framerate=60/1',
                '!', 'videoscale', 'method=1',
                '!', 'video/x-raw,width=1920,height=1080',
                '!', 'videoconvert',
                '!', 'x264enc', 
                'bitrate=4000', 'tune=zerolatency', 'speed-preset=veryfast', 
                'key-int-max=60', 'bframes=0', 'cabac=false', 'dct8x8=false',
                'ref=1', 'qp-min=10', 'qp-max=30', 'threads=4',
                '!', 'mpegtsmux',
                '!', 'srtsink', 
                f'uri={self.srt_url}?mode=caller&latency=200'
            ]
            
            logger.info(f"🚀 Avvio stream verso: {self.srt_url}")
            
            self.gst_process = subprocess.Popen(
                pipeline,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=dict(os.environ, DISPLAY=':99')
            )
            
            self.is_streaming = True
            logger.info("✅ Stream avviato")
            return True
            
        except Exception as e:
            logger.error(f"Errore avvio stream: {e}")
            return False
    
    def stop_stream(self):
        """Ferma streaming"""
        try:
            if self.gst_process:
                self.gst_process.terminate()
                self.gst_process.wait(timeout=5)
            self.is_streaming = False
            logger.info("✅ Stream fermato")
            return True
        except Exception as e:
            logger.error(f"Errore stop stream: {e}")
            return False

class StreamVaultHandler(BaseHTTPRequestHandler):
    """Handler HTTP per interfaccia web"""
    
    def __init__(self, *args, config_manager=None, vpn_manager=None, streamer=None, **kwargs):
        self.config = config_manager
        self.vpn = vpn_manager
        self.streamer = streamer
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Gestisce richieste GET"""
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(self.get_main_page().encode('utf-8'))
        elif self.path == '/get_config_status':
            self.send_json_response({
                "success": True,
                "config": {
                    "has_vpn_token": self.config.has_vpn_token(),
                    "auto_login": self.config.get("nordvpn.auto_login", False),
                    "default_country": self.config.get("nordvpn.default_country", "United_States"),
                    "last_vpn_country": self.config.get("last_used.vpn_country", "United_States"),
                    "last_srt_url": self.config.get("last_used.srt_url", ""),
                    "default_srt_url": self.config.get("streamvault.default_srt_url", "")
                }
            })
        elif self.path == '/status':
            vnc_available = os.path.exists('/tmp/.X99-lock')
            self.send_json_response({
                "vnc_display": vnc_available,
                "audio_sink": True,  # Assumiamo sempre disponibile
                "stream_active": self.streamer.is_streaming,
                "srt_url": self.streamer.srt_url
            })
        elif self.path == '/vpn/status':
            success, connected, location = self.vpn.get_status()
            self.send_json_response({
                "success": success,
                "connected": connected,
                "location": location
            })
        else:
            self.send_error(404)
    
    def do_POST(self):
        """Gestisce richieste POST"""
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8')) if post_data else {}
        except:
            data = {}
        
        if self.path == '/start':
            srt_url = data.get('srt_url', self.streamer.srt_url)
            success = self.streamer.start_stream(srt_url)
            if success:
                self.config.set("last_used.srt_url", srt_url)
            self.send_json_response({"success": success})
            
        elif self.path == '/stop':
            success = self.streamer.stop_stream()
            self.send_json_response({"success": success})
            
        elif self.path == '/vpn/login_token':
            token = data.get('token', '')
            success, message = self.vpn.login_with_token(token)
            self.send_json_response({"success": success, "message": message})
            
        elif self.path == '/vpn/connect_firefox':
            country = data.get('country', '')
            success, message = self.vpn.connect_vpn_complete(country if country else None)
            self.send_json_response({"success": success, "message": message})
            
        elif self.path == '/vpn/disconnect':
            success, message = self.vpn.disconnect_vpn()
            self.send_json_response({"success": success, "message": message})
            
        elif self.path == '/vpn/status':
            success, connected, location, details = self.vpn.get_status()
            response = {
                "success": success,
                "connected": connected,
                "location": location
            }
            # Add detailed info if connected
            if connected and details:
                response.update(details)
            
            self.send_json_response(response)
            
        elif self.path == '/config/clear_token':
            logout = data.get('logout', True)
            if logout:
                # Use logout with persist-token to preserve token for future use
                success, message = self.vpn.logout_preserve_token()
                if not success:
                    logger.warning(f"Logout failed: {message}, proceeding anyway")
            self.config.set("nordvpn.token", "")
            self.config.set("nordvpn.auto_login", False)
            self.send_json_response({"success": True, "message": "Token cleared (preserved for reuse)"})
            
        elif self.path == '/browser/navigate':
            url = data.get('url', '')
            if url:
                success = self.navigate_firefox(url)
                self.send_json_response({"success": success, "message": f"Navigated to {url}" if success else "Navigation failed"})
            else:
                self.send_json_response({"success": False, "message": "URL required"})
                
        # Configuration endpoints
        elif self.path == '/config/get':
            self.send_json_response({
                "success": True,
                "config": {
                    "servers": self.config.get("servers", {}),
                    "quick_links": self.config.get("quick_links", []),
                    "last_used": self.config.get("last_used", {})
                }
            })
            
        elif self.path == '/config/save_quick_links':
            quick_links = data.get('quick_links', [])
            self.config.set("quick_links", quick_links)
            self.send_json_response({"success": True, "message": "Quick links saved"})
            
        elif self.path == '/config/save_servers':
            servers = data.get('servers', {})
            self.config.set("servers", servers)
            self.send_json_response({"success": True, "message": "Servers configuration saved"})
            
        elif self.path == '/config/save_last_used':
            last_used = data.get('last_used', {})
            for key, value in last_used.items():
                self.config.set(f"last_used.{key}", value)
            self.send_json_response({"success": True, "message": "Preferences saved"})
                
        else:
            self.send_error(404)
    
    def send_json_response(self, data):
        """Invia risposta JSON"""
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))
    
    def navigate_firefox(self, url):
        """Naviga Firefox verso un nuovo URL usando xdotool"""
        try:
            import subprocess
            import time
            
            # Usa xdotool per controllare Firefox esistente
            commands = [
                # Attiva Firefox
                ['xdotool', 'search', '--name', 'firefox', 'windowactivate'],
                # Aspetta un po'
                ['sleep', '1'],
                # Seleziona tutto nella barra indirizzi
                ['xdotool', 'key', 'ctrl+l'],
                # Aspetta un po'
                ['sleep', '0.5'],
                # Digita il nuovo URL
                ['xdotool', 'type', '--delay', '50', url],
                # Premi Invio
                ['xdotool', 'key', 'Return']
            ]
            
            # Esegui i comandi nell'ambiente del container
            for cmd in commands:
                result = subprocess.run(
                    cmd,
                    env=dict(os.environ, DISPLAY=':99'),
                    capture_output=True,
                    text=True
                )
                if result.returncode != 0 and cmd[0] != 'sleep':
                    logger.warning(f"Command failed: {' '.join(cmd)} - {result.stderr}")
            
            logger.info(f"🌐 Firefox navigated to: {url}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Navigation failed: {e}")
            return False
    
    def get_main_page(self):
        """Interfaccia principale professionale con configurazione avanzata"""
        try:
            # Cerca il file dell'interfaccia migliorata
            interface_path = os.path.join(os.path.dirname(__file__), 'improved_interface.html')
            if os.path.exists(interface_path):
                with open(interface_path, 'r', encoding='utf-8') as f:
                    return f.read()
            logger.warning("Improved interface file not found, using fallback")
        except Exception as e:
            logger.error(f"Error loading improved interface: {e}")
        
        # Fallback a interfaccia semplice
        return """<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>StreamVault Pro - VPN Streaming Control</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: #0F1419;
            color: #ffffff;
            min-height: 100vh;
        }
        .header {
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            padding: 20px 0;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
        }
        .header-content {
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 20px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .logo {
            display: flex;
            align-items: center;
            gap: 15px;
        }
        .logo-icon {
            width: 40px;
            height: 40px;
            background: linear-gradient(45deg, #ff6b6b, #ee5a24);
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            font-weight: bold;
        }
        .logo-text {
            font-size: 24px;
            font-weight: 700;
            color: #ffffff;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 40px 20px;
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
        }
        .card {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 16px;
            padding: 30px;
            backdrop-filter: blur(10px);
            transition: all 0.3s ease;
        }
        .card:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
        }
        .card-title {
            font-size: 20px;
            font-weight: 600;
            margin-bottom: 20px;
            color: #ffffff;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .status-indicator {
            width: 12px;
            height: 12px;
            border-radius: 50%;
        }
        .status-connected {
            background: #10b981;
            box-shadow: 0 0 10px rgba(16, 185, 129, 0.5);
        }
        .status-disconnected {
            background: #ef4444;
            box-shadow: 0 0 10px rgba(239, 68, 68, 0.5);
        }
        .ip-display {
            background: rgba(0, 0, 0, 0.3);
            border-radius: 12px;
            padding: 20px;
            margin: 20px 0;
            border-left: 4px solid #3b82f6;
        }
        .ip-label {
            font-size: 14px;
            color: #9ca3af;
            margin-bottom: 5px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .ip-value {
            font-size: 18px;
            font-weight: 600;
            color: #ffffff;
            font-family: 'Monaco', 'Menlo', monospace;
        }
        .btn {
            background: linear-gradient(45deg, #3b82f6, #1d4ed8);
            color: white;
            border: none;
            padding: 16px 24px;
            border-radius: 12px;
            cursor: pointer;
            font-size: 16px;
            font-weight: 600;
            margin: 10px 0;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(59, 130, 246, 0.3);
            width: 100%;
        }
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(59, 130, 246, 0.4);
        }
        .btn-success {
            background: linear-gradient(45deg, #10b981, #059669);
            box-shadow: 0 4px 15px rgba(16, 185, 129, 0.3);
        }
        .btn-danger {
            background: linear-gradient(45deg, #ef4444, #dc2626);
            box-shadow: 0 4px 15px rgba(239, 68, 68, 0.3);
        }
        .btn-primary {
            background: linear-gradient(45deg, #3b82f6, #2563eb);
            box-shadow: 0 4px 15px rgba(59, 130, 246, 0.3);
        }
        .btn-small {
            padding: 8px 16px;
            font-size: 12px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            background: linear-gradient(45deg, #6b7280, #4b5563);
            color: white;
            transition: all 0.3s;
        }
        .btn-small:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 15px rgba(107, 114, 128, 0.3);
        }
        .input-group {
            margin: 20px 0;
        }
        .input-label {
            display: block;
            font-size: 14px;
            color: #9ca3af;
            margin-bottom: 8px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .input-field {
            width: 100%;
            padding: 16px;
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 12px;
            color: #ffffff;
            font-size: 16px;
            transition: all 0.3s ease;
        }
        .input-field:focus {
            outline: none;
            border-color: #3b82f6;
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
        }
        .full-width {
            grid-column: 1 / -1;
        }
        .info-box {
            background: rgba(59, 130, 246, 0.1);
            border: 1px solid rgba(59, 130, 246, 0.3);
            border-radius: 12px;
            padding: 16px;
            margin: 16px 0;
        }
        @media (max-width: 768px) {
            .container {
                grid-template-columns: 1fr;
                padding: 20px;
            }
        }
    </style>
</head>
<body>
    <div class="header">
        <div class="header-content">
            <div class="logo">
                <div class="logo-icon">T</div>
                <div class="logo-text">StreamVault Pro</div>
            </div>
            <div style="font-size: 14px; color: rgba(255,255,255,0.8);">
                VPN Streaming Control System
            </div>
        </div>
    </div>

    <div class="container">
        <!-- VPN Control Card -->
        <div class="card">
            <div class="card-title">
                🔐 VPN Connection
                <div class="status-indicator status-disconnected" id="vpnIndicator"></div>
            </div>
            
            <div id="ipSection" style="display:none;">
                <div class="ip-display">
                    <div class="ip-label">Current IP (VPN)</div>
                    <div class="ip-value" id="currentIP">Loading...</div>
                </div>
                <div class="ip-display">
                    <div class="ip-label">Original IP (No VPN)</div>
                    <div class="ip-value" id="originalIP">Loading...</div>
                </div>
            </div>
            
            <div id="loginSection">
                <div class="input-group">
                    <label class="input-label">NordVPN Token</label>
                    <input type="password" id="loginToken" class="input-field" placeholder="Enter your access token">
                </div>
                <button class="btn" onclick="loginVPNToken()">🔑 Login with Token</button>
                
                <div class="info-box">
                    <strong>Need a token?</strong><br>
                    Get your access token from NordVPN dashboard
                </div>
            </div>
            
            <div id="vpnControls" style="display:none;">
                <div class="input-group">
                    <label class="input-label">Select Country</label>
                    <select id="countrySelect" class="input-field">
                        <option value="">Auto-select best server</option>
                        <option value="United_States">United States</option>
                        <option value="United_Kingdom">United Kingdom</option>
                        <option value="Germany">Germany</option>
                        <option value="Italy">Italy</option>
                        <option value="France">France</option>
                        <option value="Spain">Spain</option>
                        <option value="Netherlands">Netherlands</option>
                        <option value="Canada">Canada</option>
                        <option value="Australia">Australia</option>
                        <option value="Japan">Japan</option>
                    </select>
                </div>
                
                <button class="btn btn-success" onclick="connectVPNFirefox()">
                    🌐 Connect VPN
                </button>
                <button class="btn btn-danger" onclick="disconnectVPN()">
                    ❌ Disconnect VPN
                </button>
                
                <button class="btn" onclick="clearSavedToken()" style="background: #6b7280;">
                    🗑️ Clear Saved Token
                </button>
            </div>
        </div>

        <!-- Streaming Control Card -->
        <div class="card">
            <div class="card-title">
                🎬 Stream Control
                <div class="status-indicator status-disconnected" id="streamIndicator"></div>
            </div>
            
            <div class="input-group">
                <label class="input-label">SRT Server URL</label>
                <input type="text" id="srtUrl" class="input-field" 
                       value="srt://direct-prod-base.wyscout.com:10080" 
                       placeholder="srt://server:port">
            </div>
            
            <button class="btn btn-success" onclick="startStream()">
                🚀 Start Stream
            </button>
            <button class="btn btn-danger" onclick="stopStream()">
                🛑 Stop Stream
            </button>
            
            <div class="info-box">
                <strong>VNC Access:</strong><br>
                <a href="http://localhost:7900" target="_blank" style="color: #3b82f6;">localhost:7900</a> (noVNC Web Interface)<br>
                <a href="vnc://localhost:5904" target="_blank" style="color: #3b82f6;">vnc://localhost:5904</a> (VNC Client)
            </div>
        </div>

        <!-- Browser Control Card -->
        <div class="card">
            <div class="card-title">
                🌐 Browser Control
                <div class="status-indicator status-connected" id="browserIndicator"></div>
            </div>
            
            <div class="input-group">
                <label class="input-label">Navigate to URL</label>
                <input type="text" id="browserUrl" class="input-field" 
                       value="https://espn.com" 
                       placeholder="https://example.com">
            </div>
            
            <div class="btn-group">
                <button class="btn btn-primary" onclick="navigateBrowser()">
                    🚀 Navigate
                </button>
            </div>
            
            <div class="quick-links" style="margin-top: 15px;">
                <label class="input-label">Quick Links</label>
                <div style="display: flex; gap: 10px; flex-wrap: wrap;">
                    <button class="btn-small" onclick="navigateToSite('https://espn.com')">ESPN</button>
                    <button class="btn-small" onclick="navigateToSite('https://cnn.com')">CNN</button>
                    <button class="btn-small" onclick="navigateToSite('https://youtube.com')">YouTube</button>
                    <button class="btn-small" onclick="navigateToSite('https://netflix.com')">Netflix</button>
                    <button class="btn-small" onclick="navigateToSite('https://twitch.tv')">Twitch</button>
                </div>
            </div>
        </div>

        <!-- System Status Card -->
        <div class="card full-width">
            <div class="card-title">📊 System Status</div>
            <div id="systemStatus">
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px;">
                    <div class="info-box">
                        <strong>VNC Display</strong><br>
                        <span id="vncStatus">Checking...</span>
                    </div>
                    <div class="info-box">
                        <strong>Audio System</strong><br>
                        <span id="audioStatus">Checking...</span>
                    </div>
                    <div class="info-box">
                        <strong>Stream Status</strong><br>
                        <span id="streamStatus">Inactive</span>
                    </div>
                    <div class="info-box">
                        <strong>VPN Status</strong><br>
                        <span id="vpnStatusText">Checking...</span>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let originalIP = null;
        let isVPNConnected = false;

        function startStream() {
            const srtUrl = document.getElementById('srtUrl').value;
            fetch('/start', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({srt_url: srtUrl})
            })
            .then(response => response.json())
            .then(data => {
                showNotification(data.success ? '✅ Stream started!' : '❌ Failed to start stream', 
                               data.success ? 'success' : 'error');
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
                showNotification(data.success ? '✅ Stream stopped!' : '❌ Failed to stop stream',
                               data.success ? 'success' : 'error');
                updateStatus();
            });
        }
        
        function updateStatus() {
            fetch('/status')
            .then(response => response.json())
            .then(response => {
                document.getElementById('vncStatus').innerHTML = 
                    response.vnc_display ? '🟢 Available' : '🔴 Unavailable';
                document.getElementById('audioStatus').innerHTML = 
                    response.audio_sink ? '🟢 Available' : '🔴 Unavailable';
                document.getElementById('streamStatus').innerHTML = 
                    response.stream_active ? '🟢 Active' : '⚫ Inactive';
                
                const streamIndicator = document.getElementById('streamIndicator');
                streamIndicator.className = 'status-indicator ' + 
                    (response.stream_active ? 'status-connected' : 'status-disconnected');
            });
        }
        
        function loginVPNToken() {
            const token = document.getElementById('loginToken').value;
            if (!token) {
                showNotification('Please enter your access token', 'warning');
                return;
            }
            
            fetch('/vpn/login_token', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({token: token})
            })
            .then(response => response.json())
            .then(data => {
                showNotification(data.message, data.success ? 'success' : 'error');
                if (data.success) {
                    document.getElementById('loginSection').style.display = 'none';
                    document.getElementById('vpnControls').style.display = 'block';
                    getOriginalIP();
                }
            });
        }
        
        function connectVPNFirefox() {
            const country = document.getElementById('countrySelect').value;
            showNotification('🔄 Connecting to VPN...', 'info');
            
            fetch('/vpn/connect_firefox', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({country: country})
            })
            .then(response => response.json())
            .then(data => {
                showNotification(data.message, data.success ? 'success' : 'error');
                updateVPNStatus();
                if (data.success) {
                    setTimeout(getCurrentIP, 3000);
                }
            });
        }
        
        function disconnectVPN() {
            fetch('/vpn/disconnect', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({})
            })
            .then(response => response.json())
            .then(data => {
                showNotification(data.message, data.success ? 'success' : 'error');
                updateVPNStatus();
                if (data.success) {
                    hideIPSection();
                }
            });
        }
        
        function updateVPNStatus() {
            fetch('/vpn/status', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({})
            })
            .then(response => response.json())
            .then(data => {
                const statusElement = document.getElementById('vpnStatusText');
                const indicator = document.getElementById('vpnIndicator');
                
                if (data.success) {
                    if (data.connected) {
                        statusElement.innerHTML = `🟢 Connected to ${data.location || 'VPN'}`;
                        indicator.className = 'status-indicator status-connected';
                        isVPNConnected = true;
                        showIPSection();
                        getCurrentIP();
                    } else {
                        statusElement.innerHTML = '🔴 Disconnected';
                        indicator.className = 'status-indicator status-disconnected';
                        isVPNConnected = false;
                        hideIPSection();
                    }
                } else {
                    statusElement.innerHTML = '❓ Status unknown';
                    indicator.className = 'status-indicator status-disconnected';
                }
            });
        }
        
        function getOriginalIP() {
            fetch('https://api.ipify.org?format=json')
            .then(response => response.json())
            .then(data => {
                originalIP = data.ip;
                updateIPDisplay();
            })
            .catch(error => {
                console.log('Could not get original IP:', error);
                originalIP = 'Unknown';
                updateIPDisplay();
            });
        }
        
        function getCurrentIP() {
            fetch('https://api.ipify.org?format=json')
            .then(response => response.json())
            .then(data => {
                document.getElementById('currentIP').textContent = data.ip;
                
                fetch(`https://ipapi.co/${data.ip}/json/`)
                .then(response => response.json())
                .then(locationData => {
                    const location = `${locationData.city || 'Unknown'}, ${locationData.country_name || 'Unknown'}`;
                    document.getElementById('currentIP').textContent = `${data.ip} (${location})`;
                })
                .catch(error => {
                    console.log('Could not get location info:', error);
                });
            })
            .catch(error => {
                console.log('Could not get current IP:', error);
                document.getElementById('currentIP').textContent = 'Error getting IP';
            });
        }
        
        function updateIPDisplay() {
            if (originalIP) {
                document.getElementById('originalIP').textContent = originalIP;
            }
        }
        
        function showIPSection() {
            document.getElementById('ipSection').style.display = 'block';
        }
        
        function hideIPSection() {
            document.getElementById('ipSection').style.display = 'none';
        }

        function navigateBrowser() {
            const url = document.getElementById('browserUrl').value;
            if (!url) {
                showNotification('Please enter a URL', 'error');
                return;
            }
            
            // Add https:// if not present
            let formattedUrl = url;
            if (!url.startsWith('http://') && !url.startsWith('https://')) {
                formattedUrl = 'https://' + url;
            }
            
            fetch('/browser/navigate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: formattedUrl })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showNotification('✅ Browser navigated to: ' + formattedUrl, 'success');
                    document.getElementById('browserIndicator').className = 'status-indicator status-connected';
                } else {
                    showNotification('❌ Navigation failed: ' + data.message, 'error');
                    document.getElementById('browserIndicator').className = 'status-indicator status-disconnected';
                }
            })
            .catch(error => {
                showNotification('❌ Navigation error: ' + error, 'error');
                document.getElementById('browserIndicator').className = 'status-indicator status-disconnected';
            });
        }
        
        function navigateToSite(url) {
            document.getElementById('browserUrl').value = url;
            navigateBrowser();
        }

        function clearSavedToken() {
            if (confirm('Are you sure you want to clear the saved token?')) {
                fetch('/config/clear_token', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ logout: true })
                })
                .then(response => response.json())
                .then(data => {
                    showNotification(data.message, 'success');
                    if (data.success) {
                        setTimeout(() => location.reload(), 1500);
                    }
                });
            }
        }
        
        function loadConfig() {
            fetch('/get_config_status')
            .then(response => response.json())
            .then(data => {
                if (data.success && data.config) {
                    const config = data.config;
                    
                    if (config.has_vpn_token && config.auto_login) {
                        document.getElementById('loginSection').style.display = 'none';
                        document.getElementById('vpnControls').style.display = 'block';
                        getOriginalIP();
                    }
                    
                    setTimeout(() => {
                        const countrySelect = document.getElementById('countrySelect');
                        if (countrySelect && config.last_vpn_country) {
                            countrySelect.value = config.last_vpn_country;
                        }
                    }, 1000);
                }
            });
        }
        
        function showNotification(message, type) {
            const notification = document.createElement('div');
            notification.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                padding: 16px 24px;
                border-radius: 12px;
                color: white;
                font-weight: 600;
                z-index: 1000;
                max-width: 400px;
                opacity: 0;
                transform: translateY(-20px);
                transition: all 0.3s ease;
            `;
            
            switch(type) {
                case 'success':
                    notification.style.background = 'linear-gradient(45deg, #10b981, #059669)';
                    break;
                case 'error':
                    notification.style.background = 'linear-gradient(45deg, #ef4444, #dc2626)';
                    break;
                case 'warning':
                    notification.style.background = 'linear-gradient(45deg, #f59e0b, #d97706)';
                    break;
                default:
                    notification.style.background = 'linear-gradient(45deg, #3b82f6, #1d4ed8)';
            }
            
            notification.textContent = message;
            document.body.appendChild(notification);
            
            setTimeout(() => {
                notification.style.opacity = '1';
                notification.style.transform = 'translateY(0)';
            }, 100);
            
            setTimeout(() => {
                notification.style.opacity = '0';
                notification.style.transform = 'translateY(-20px)';
                setTimeout(() => notification.remove(), 300);
            }, 3000);
        }
        
        function initializePage() {
            updateStatus();
            updateVPNStatus();
            loadConfig();
        }
        
        setInterval(() => {
            updateStatus();
            updateVPNStatus();
        }, 10000);
        
        document.addEventListener('DOMContentLoaded', initializePage);
    </script>
</body>
</html>"""
    
    def log_message(self, format, *args):
        """Silenzia log HTTP"""
        pass

def create_handler_class(config, vpn, streamer):
    """Crea classe handler con dipendenze"""
    def handler(*args, **kwargs):
        return StreamVaultHandler(*args, config_manager=config, vpn_manager=vpn, streamer=streamer, **kwargs)
    return handler

def main():
    """Main function"""
    logger.info("🚀 Starting StreamVault Pro")
    
    # Initialize components
    config = ConfigManager()
    vpn = NordVPNManager(config)
    streamer = AVStreamer()
    
    # Start web server
    handler_class = create_handler_class(config, vpn, streamer)
    server = HTTPServer(('0.0.0.0', 8080), handler_class)
    
    logger.info("🌐 Server started on http://0.0.0.0:8080")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("🛑 Server stopped")
        streamer.stop_stream()

if __name__ == "__main__":
    main()
