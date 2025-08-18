#!/bin/bash

# Script di avvio per StreamVault Pro con VNC support
echo "🚀 Avvio StreamVault Pro con supporto VNC..."

# Crea le directory di log se non esistono
mkdir -p /var/log/supervisor

# Imposta le variabili d'ambiente
export DISPLAY=:99
export SE_SCREEN_WIDTH=1920
export SE_SCREEN_HEIGHT=1080

# Avvia supervisord che gestirà tutti i servizi
echo "📊 Avvio supervisord per gestire tutti i servizi..."
exec /usr/bin/supervisord -c /etc/supervisor/conf.d/supervisord.conf
