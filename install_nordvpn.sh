#!/bin/bash

echo "🔄 Installazione automatica NordVPN..."

# NordVPN ha repository ufficiali - molto più affidabile!
echo "📦 Aggiunta repository ufficiale NordVPN..."

# Aggiungi chiave GPG NordVPN
wget -qO- https://repo.nordvpn.com/gpg/nordvpn_public.asc | gpg --dearmor | tee /usr/share/keyrings/nordvpn.gpg >/dev/null

# Aggiungi repository
echo "deb [signed-by=/usr/share/keyrings/nordvpn.gpg] https://repo.nordvpn.com/deb/nordvpn/debian stable main" | tee /etc/apt/sources.list.d/nordvpn.list

# Aggiorna package list
apt-get update

# Installa NordVPN
echo "✅ Installazione NordVPN dal repository ufficiale..."
if apt-get install -y nordvpn; then
    echo "✅ NordVPN installato con successo!"
    
    # Configura gruppo nordvpn
    groupadd -f nordvpn
    usermod -aG nordvpn root
    
    # Crea symlink per compatibilità
    ln -sf /usr/bin/nordvpn /usr/local/bin/nordvpn
    
    # Test installazione
    nordvpn --version
    
    echo "🎯 NordVPN pronto!"
    echo "📱 Attivazione dalla web UI: nordvpn login"
    echo "🌍 Connessione: nordvpn connect italy"
    echo "📊 Stato: nordvpn status"
    
    exit 0
else
    echo "❌ Errore durante l'installazione NordVPN"
    exit 1
fi
