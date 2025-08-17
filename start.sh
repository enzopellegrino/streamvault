#!/bin/bash

# Script di avvio per Selenium Firefox

echo "=== TabCast con Selenium Firefox ==="
echo "VNC: localhost:5900 (password: secret)"
echo "HTTP: localhost:8080 (control panel)"
echo "Selenium: localhost:4444"
echo "SRT: srt://direct-prod-base.wyscout.com:10080"
echo "========================="

# Avvia Selenium Grid in background
/opt/bin/entry_point.sh &

# Aspetta che Selenium sia pronto
sleep 15

# Inizializza NordVPN se disponibile
if command -v nordvpn >/dev/null 2>&1; then
    echo "✅ NordVPN trovato, configurazione servizio..."
    
    # Configura gruppo nordvpn per l'utente root
    groupadd -f nordvpn
    usermod -aG nordvpn root
    
    # Avvia il servizio NordVPN
    echo "🔧 Avvio servizio NordVPN..."
    /etc/init.d/nordvpn start || echo "⚠️ Servizio NordVPN avviato in background"
    
    # Aspetta che il servizio sia pronto
    sleep 3
    
    # Verifica stato
    nordvpn --version
    timeout 5 nordvpn status || echo "ℹ️ NordVPN daemon avviato - login dalla web UI"
    
    # Configura iptables per split tunneling (crea catena se non esiste)
    echo "🔧 Preparazione split tunneling..."
    iptables -t mangle -N FIREFOX_VPN 2>/dev/null || true
    
    echo "✅ NordVPN pronto per split tunneling dalla web interface"
else
    echo "⚠️ NordVPN non installato - funzionalità VPN disabilitate"
    echo "💡 Per installare: ./install_nordvpn.sh durante il build"
fi

# Configura audio PulseAudio per container
su seluser -c "pulseaudio --kill 2>/dev/null || true"
su seluser -c "pulseaudio --start --exit-idle-time=-1"
sleep 2
su seluser -c "pactl load-module module-null-sink sink_name=dummy"
su seluser -c "pactl set-default-sink dummy"

# Riavvia Firefox per riconoscere l'audio
su seluser -c "pkill firefox 2>/dev/null || true"
sleep 2
su seluser -c "DISPLAY=:99 firefox --no-sandbox > /dev/null 2>&1 &"

# Audio: Usa GStreamer audiotestsrc (sempre disponibile)

# Crea icona Firefox sul desktop
mkdir -p /home/seluser/Desktop
cat > /home/seluser/Desktop/firefox.desktop << 'EOF'
[Desktop Entry]
Name=Firefox Browser
Comment=Browse the World Wide Web
Exec=firefox --no-sandbox
Icon=firefox
Terminal=false
Type=Application
Categories=Network;WebBrowser;
EOF

chmod +x /home/seluser/Desktop/firefox.desktop
chown -R seluser:seluser /home/seluser/Desktop

# Avvia Firefox automaticamente su ESPN
su - seluser -c "DISPLAY=:99 firefox --no-sandbox https://www.espn.com &" &

# Avvia VNC server aggiuntivo senza password
x11vnc -display :99 -nopw -listen 0.0.0.0 -forever -shared -rfbport 5900 &

# Crea directory logs
mkdir -p /app/logs

# Determina quale script eseguire
SCRIPT_MODE=${SCRIPT_MODE:-"video"}  # default solo video

if [ "$SCRIPT_MODE" = "av" ]; then
    echo "🎬 Modalità: Audio + Video (main_av.py)"
    PYTHON_SCRIPT="main_av.py"
else
    echo "📹 Modalità: Solo Video (main_video_only.py)"
    PYTHON_SCRIPT="main_video_only.py"
fi

# Avvia l'applicazione principale
echo "🚀 Avvio $PYTHON_SCRIPT..."
cd /app
python3 $PYTHON_SCRIPT
