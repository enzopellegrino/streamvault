#!/usr/bin/env python3
"""
StreamVault Pro - Professional VPN Streaming Control
Advanced interface with Config and Operational sections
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

# Copy all the existing VPN and Streamer classes here (abbreviated for clarity)
# The full file would contain NordVPNManager and SRTStreamer classes from the original

class StreamVaultHandler(BaseHTTPRequestHandler):
    """HTTP Request Handler with improved interface"""
    
    def __init__(self, config, vpn, streamer, *args, **kwargs):
        self.config = config
        self.vpn = vpn
        self.streamer = streamer
        super().__init__(*args, **kwargs)

    def do_GET(self):
        """Gestisce richieste GET"""
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(self.get_main_page().encode('utf-8'))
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

        # Configuration endpoints
        if self.path == '/config/get':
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
        
        # Existing endpoints would be here...
        else:
            self.send_error(404)
    
    def send_json_response(self, data):
        """Invia risposta JSON"""
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def get_main_page(self):
        """New improved interface with Config and Operational tabs"""
        return """<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>StreamVault Pro - Advanced Control</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0F1419; color: #ffffff; min-height: 100vh;
        }
        .header {
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            padding: 20px 0; box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        }
        .header-content {
            max-width: 1400px; margin: 0 auto; padding: 0 20px;
            display: flex; align-items: center; justify-content: space-between;
        }
        .logo { display: flex; align-items: center; gap: 15px; }
        .logo-icon {
            width: 40px; height: 40px; background: linear-gradient(45deg, #ff6b6b, #ee5a24);
            border-radius: 10px; display: flex; align-items: center; justify-content: center;
            font-size: 20px; font-weight: bold;
        }
        .logo-text { font-size: 24px; font-weight: 700; color: #ffffff; }
        .nav-tabs {
            display: flex; gap: 5px; background: rgba(255,255,255,0.1);
            border-radius: 10px; padding: 5px;
        }
        .nav-tab {
            padding: 12px 24px; border-radius: 8px; background: transparent;
            color: rgba(255,255,255,0.7); border: none; cursor: pointer;
            font-weight: 600; transition: all 0.3s ease;
        }
        .nav-tab.active { background: rgba(255,255,255,0.2); color: #ffffff; }
        .nav-tab:hover { background: rgba(255,255,255,0.15); color: #ffffff; }
        .container { max-width: 1400px; margin: 0 auto; padding: 30px 20px; }
        .tab-content { display: none; }
        .tab-content.active { display: block; }
        .section-grid {
            display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 25px;
        }
        .card {
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            border-radius: 16px; padding: 25px; box-shadow: 0 8px 32px rgba(0,0,0,0.3);
            border: 1px solid rgba(255,255,255,0.1);
        }
        .card-title {
            font-size: 18px; font-weight: 700; margin-bottom: 20px; color: #ffffff;
            display: flex; align-items: center; justify-content: space-between;
        }
        .input-group { margin-bottom: 20px; }
        .input-label {
            display: block; font-weight: 600; margin-bottom: 8px; color: #e5e7eb;
        }
        .input-field, .select-field {
            width: 100%; padding: 12px 16px; border: 2px solid rgba(255,255,255,0.1);
            border-radius: 8px; background: rgba(255,255,255,0.05); color: #ffffff;
            font-size: 14px; transition: all 0.3s ease;
        }
        .input-field:focus, .select-field:focus {
            outline: none; border-color: #3b82f6; background: rgba(255,255,255,0.1);
        }
        .btn {
            padding: 12px 20px; border: none; border-radius: 8px; font-weight: 600;
            cursor: pointer; transition: all 0.3s ease; margin-right: 10px; margin-bottom: 10px;
        }
        .btn-primary { background: linear-gradient(135deg, #3b82f6, #1d4ed8); color: white; }
        .btn-success { background: linear-gradient(135deg, #10b981, #059669); color: white; }
        .btn-danger { background: linear-gradient(135deg, #ef4444, #dc2626); color: white; }
        .btn-secondary { background: #6b7280; color: white; }
        .btn:hover { transform: translateY(-2px); }
        .status-indicator {
            width: 12px; height: 12px; border-radius: 50%; display: inline-block;
        }
        .status-connected { background: #10b981; box-shadow: 0 0 10px rgba(16,185,129,0.5); }
        .status-disconnected { background: #ef4444; box-shadow: 0 0 10px rgba(239,68,68,0.5); }
        .info-box {
            background: rgba(59,130,246,0.1); border: 1px solid rgba(59,130,246,0.3);
            border-radius: 8px; padding: 15px; margin-top: 15px;
        }
        .quick-link-item {
            display: flex; align-items: center; gap: 10px; padding: 8px;
            background: rgba(255,255,255,0.05); border-radius: 6px;
            border: 1px solid rgba(255,255,255,0.1); margin-bottom: 10px;
        }
        .quick-link-item input {
            flex: 1; background: transparent; border: none; color: white; font-size: 12px;
        }
        .quick-link-item input:focus { outline: none; }
        .remove-btn {
            background: #ef4444; color: white; border: none; border-radius: 4px;
            width: 20px; height: 20px; font-size: 12px; cursor: pointer;
        }
        .server-item {
            background: rgba(255,255,255,0.05); border-radius: 8px; padding: 15px;
            margin-bottom: 15px; border: 1px solid rgba(255,255,255,0.1);
        }
        .channel-grid {
            display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
            gap: 10px; margin-top: 10px;
        }
        .channel-item { display: flex; align-items: center; gap: 5px; font-size: 12px; }
        .channel-item input {
            width: 60px; padding: 4px 8px; background: rgba(255,255,255,0.1);
            border: 1px solid rgba(255,255,255,0.2); border-radius: 4px;
            color: white; font-size: 11px;
        }
    </style>
</head>
<body>
    <div class="header">
        <div class="header-content">
            <div class="logo">
                <div class="logo-icon">🎬</div>
                <div class="logo-text">StreamVault Pro</div>
            </div>
            <div class="nav-tabs">
                <button class="nav-tab active" onclick="switchTab('config')">⚙️ Config</button>
                <button class="nav-tab" onclick="switchTab('operational')">🎮 Operativo</button>
            </div>
        </div>
    </div>

    <div class="container">
        <!-- CONFIG TAB -->
        <div id="config-tab" class="tab-content active">
            <div class="section-grid">
                <!-- Quick Links Configuration -->
                <div class="card">
                    <div class="card-title">🔗 Quick Links Configuration</div>
                    <div id="quick-links-container"></div>
                    <button class="btn btn-primary" onclick="addQuickLink()">➕ Add Link</button>
                    <button class="btn btn-success" onclick="saveQuickLinks()">💾 Save Links</button>
                </div>

                <!-- Server Configuration -->
                <div class="card">
                    <div class="card-title">🌐 Server Configuration</div>
                    <div id="servers-container"></div>
                    <button class="btn btn-primary" onclick="addServer()">➕ Add Server</button>
                    <button class="btn btn-success" onclick="saveServers()">💾 Save Servers</button>
                </div>
            </div>
        </div>

        <!-- OPERATIONAL TAB -->
        <div id="operational-tab" class="tab-content">
            <div class="section-grid">
                <!-- Stream Control -->
                <div class="card">
                    <div class="card-title">
                        🎬 Stream Control
                        <div class="status-indicator status-disconnected" id="streamIndicator"></div>
                    </div>
                    
                    <div class="input-group">
                        <label class="input-label">Server</label>
                        <select id="streamServer" class="select-field" onchange="updateChannels()"></select>
                    </div>
                    
                    <div class="input-group">
                        <label class="input-label">Channel</label>
                        <select id="streamChannel" class="select-field"></select>
                    </div>
                    
                    <div class="input-group">
                        <label class="input-label">Complete SRT URL</label>
                        <input type="text" id="fullSrtUrl" class="input-field" readonly>
                    </div>
                    
                    <button class="btn btn-success" onclick="startStream()">🚀 Start Stream</button>
                    <button class="btn btn-danger" onclick="stopStream()">🛑 Stop Stream</button>
                </div>

                <!-- Browser Control -->
                <div class="card">
                    <div class="card-title">🌐 Browser Control</div>
                    <div class="input-group">
                        <label class="input-label">Navigate to URL</label>
                        <input type="text" id="browserUrl" class="input-field" placeholder="https://example.com">
                    </div>
                    <button class="btn btn-primary" onclick="navigateBrowser()">🚀 Navigate</button>
                    <div style="margin-top: 20px;">
                        <label class="input-label">Quick Links</label>
                        <div id="operational-quick-links" style="display: flex; gap: 10px; flex-wrap: wrap;"></div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let config = {};
        
        function switchTab(tabName) {
            document.querySelectorAll('.tab-content').forEach(tab => tab.classList.remove('active'));
            document.querySelectorAll('.nav-tab').forEach(tab => tab.classList.remove('active'));
            document.getElementById(tabName + '-tab').classList.add('active');
            event.target.classList.add('active');
        }
        
        async function loadConfig() {
            try {
                const response = await fetch('/config/get');
                const data = await response.json();
                if (data.success) {
                    config = data.config;
                    renderQuickLinks();
                    renderServers();
                    renderOperationalElements();
                }
            } catch (error) {
                console.error('Error loading config:', error);
            }
        }
        
        function renderQuickLinks() {
            const container = document.getElementById('quick-links-container');
            const quickLinks = config.quick_links || [];
            
            container.innerHTML = quickLinks.map((link, index) => `
                <div class="quick-link-item">
                    <input type="text" placeholder="Name" value="${link.name || ''}" 
                           data-index="${index}" data-field="name" onchange="updateQuickLinkData(event)">
                    <input type="text" placeholder="URL" value="${link.url || ''}" 
                           data-index="${index}" data-field="url" onchange="updateQuickLinkData(event)">
                    <button class="remove-btn" onclick="removeQuickLink(${index})">×</button>
                </div>
            `).join('');
        }
        
        function updateQuickLinkData(event) {
            const index = parseInt(event.target.dataset.index);
            const field = event.target.dataset.field;
            const value = event.target.value;
            
            if (!config.quick_links[index]) config.quick_links[index] = {};
            config.quick_links[index][field] = value;
        }
        
        function addQuickLink() {
            if (!config.quick_links) config.quick_links = [];
            config.quick_links.push({name: '', url: ''});
            renderQuickLinks();
        }
        
        function removeQuickLink(index) {
            config.quick_links.splice(index, 1);
            renderQuickLinks();
        }
        
        async function saveQuickLinks() {
            try {
                const response = await fetch('/config/save_quick_links', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({quick_links: config.quick_links})
                });
                const data = await response.json();
                if (data.success) {
                    alert('Quick links saved!');
                    renderOperationalQuickLinks();
                }
            } catch (error) {
                console.error('Error saving quick links:', error);
            }
        }
        
        function renderServers() {
            const container = document.getElementById('servers-container');
            const servers = config.servers || {};
            
            container.innerHTML = Object.entries(servers).map(([key, server]) => `
                <div class="server-item">
                    <div class="input-group">
                        <label class="input-label">Server: ${key}</label>
                        <input type="text" value="${server.name || ''}" placeholder="Display Name"
                               data-server="${key}" data-field="name" onchange="updateServerData(event)">
                        <input type="text" value="${server.url || ''}" placeholder="Base URL"
                               data-server="${key}" data-field="url" onchange="updateServerData(event)">
                    </div>
                    <div class="input-group">
                        <label class="input-label">Channels</label>
                        <div class="channel-grid">
                            ${Object.entries(server.channels || {}).map(([port, name]) => `
                                <div class="channel-item">
                                    <input type="text" value="${port}" data-server="${key}" 
                                           data-channel-port="${port}" data-field="port" onchange="updateChannelData(event)">
                                    =
                                    <input type="text" value="${name}" data-server="${key}" 
                                           data-channel-port="${port}" data-field="name" onchange="updateChannelData(event)">
                                </div>
                            `).join('')}
                        </div>
                        <button class="btn btn-secondary" onclick="addChannel('${key}')">+ Channel</button>
                    </div>
                    <button class="btn btn-danger" onclick="removeServer('${key}')">Remove Server</button>
                </div>
            `).join('');
        }
        
        function updateServerData(event) {
            const serverKey = event.target.dataset.server;
            const field = event.target.dataset.field;
            const value = event.target.value;
            config.servers[serverKey][field] = value;
        }
        
        function updateChannelData(event) {
            const serverKey = event.target.dataset.server;
            const oldPort = event.target.dataset.channelPort;
            const field = event.target.dataset.field;
            const value = event.target.value;
            
            if (field === 'port' && value !== oldPort) {
                const oldName = config.servers[serverKey].channels[oldPort];
                delete config.servers[serverKey].channels[oldPort];
                config.servers[serverKey].channels[value] = oldName;
                renderServers();
            } else if (field === 'name') {
                config.servers[serverKey].channels[oldPort] = value;
            }
        }
        
        function addChannel(serverKey) {
            if (!config.servers[serverKey].channels) config.servers[serverKey].channels = {};
            const newPort = '1008' + Object.keys(config.servers[serverKey].channels).length;
            config.servers[serverKey].channels[newPort] = 'ch' + Object.keys(config.servers[serverKey].channels).length;
            renderServers();
        }
        
        function addServer() {
            const newKey = 'server-' + Date.now();
            config.servers[newKey] = { name: 'New Server', url: 'srt://new-server.com', channels: {'10080': 'ch0'} };
            renderServers();
        }
        
        function removeServer(serverKey) {
            delete config.servers[serverKey];
            renderServers();
        }
        
        async function saveServers() {
            try {
                const response = await fetch('/config/save_servers', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({servers: config.servers})
                });
                const data = await response.json();
                if (data.success) {
                    alert('Servers saved!');
                    renderOperationalElements();
                }
            } catch (error) {
                console.error('Error saving servers:', error);
            }
        }
        
        function renderOperationalElements() {
            renderServerDropdown();
            renderOperationalQuickLinks();
        }
        
        function renderServerDropdown() {
            const select = document.getElementById('streamServer');
            const servers = config.servers || {};
            
            select.innerHTML = Object.entries(servers).map(([key, server]) => 
                `<option value="${key}">${server.name}</option>`
            ).join('');
            
            updateChannels();
        }
        
        function updateChannels() {
            const serverKey = document.getElementById('streamServer').value;
            const channelSelect = document.getElementById('streamChannel');
            const urlField = document.getElementById('fullSrtUrl');
            
            if (config.servers && config.servers[serverKey]) {
                const server = config.servers[serverKey];
                channelSelect.innerHTML = Object.entries(server.channels || {}).map(([port, name]) => 
                    `<option value="${port}">${name} (${port})</option>`
                ).join('');
                
                updateFullUrl();
            }
        }
        
        function updateFullUrl() {
            const serverKey = document.getElementById('streamServer').value;
            const channel = document.getElementById('streamChannel').value;
            const urlField = document.getElementById('fullSrtUrl');
            
            if (config.servers && config.servers[serverKey]) {
                const server = config.servers[serverKey];
                urlField.value = `${server.url}:${channel}`;
            }
        }
        
        function renderOperationalQuickLinks() {
            const container = document.getElementById('operational-quick-links');
            const quickLinks = config.quick_links || [];
            
            container.innerHTML = quickLinks.map(link => 
                `<button class="btn btn-secondary" onclick="navigateToSite('${link.url}')">${link.name}</button>`
            ).join('');
        }
        
        async function startStream() {
            updateFullUrl();
            const srtUrl = document.getElementById('fullSrtUrl').value;
            
            try {
                const response = await fetch('/start', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({srt_url: srtUrl})
                });
                const data = await response.json();
                if (data.success) {
                    alert('Stream started!');
                    document.getElementById('streamIndicator').className = 'status-indicator status-connected';
                }
            } catch (error) {
                console.error('Error starting stream:', error);
            }
        }
        
        async function stopStream() {
            try {
                const response = await fetch('/stop', { method: 'POST' });
                const data = await response.json();
                if (data.success) {
                    alert('Stream stopped!');
                    document.getElementById('streamIndicator').className = 'status-indicator status-disconnected';
                }
            } catch (error) {
                console.error('Error stopping stream:', error);
            }
        }
        
        async function navigateBrowser() {
            const url = document.getElementById('browserUrl').value;
            if (!url) return;
            
            try {
                const response = await fetch('/browser/navigate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({url: url})
                });
                const data = await response.json();
                alert(data.message);
            } catch (error) {
                console.error('Error navigating:', error);
            }
        }
        
        function navigateToSite(url) {
            document.getElementById('browserUrl').value = url;
            navigateBrowser();
        }
        
        document.addEventListener('DOMContentLoaded', loadConfig);
    </script>
</body>
</html>"""

    def log_message(self, format, *args):
        """Silenzia log HTTP"""
        pass

# Main execution would go here...
