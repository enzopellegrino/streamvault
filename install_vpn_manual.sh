#!/bin/bash

echo "🔧 Verifica installazione NordVPN nel container TabCast"
echo "====================================================="

# Verifica che il container sia in esecuzione
if ! docker ps | grep -q "streamvault-selenium"; then
    echo "❌ Container streamvault-selenium non in esecuzione"
    echo "💡 Avvia prima: ./build.sh run"
    exit 1
fi

echo "✅ Container trovato, verifica NordVPN..."

# Verifica se NordVPN è installato
docker exec streamvault-selenium nordvpn --version 2>/dev/null

if [ $? -eq 0 ]; then
    echo "✅ NordVPN già installato!"
    echo ""
    echo "🎯 Per utilizzare NordVPN:"
    echo "   1. Accedi all'interfaccia web: http://localhost:8080"
    echo "   2. Nella sezione NordVPN inserisci le tue credenziali"
    echo "   3. Seleziona un paese e connetti"
    echo ""
    echo "� Alternative da terminale:"
    echo "   docker exec -it streamvault-selenium nordvpn login"
    echo "   docker exec -it streamvault-selenium nordvpn connect italy"
    echo "   docker exec -it streamvault-selenium nordvpn status"
else
    echo "❌ NordVPN non trovato nel container"
    echo "💡 Ricostruire l'immagine: ./build.sh build"
    echo "💡 Il build automatico installa NordVPN dal repository ufficiale"
fi

echo ""
echo "🌐 Interfaccia VPN disponibile su: http://localhost:8080"
echo "🖥️ VNC Firefox: http://localhost:5900"
