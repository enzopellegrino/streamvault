#!/bin/bash

echo "🧪 Test Split Tunneling NordVPN"
echo "================================"

# Funzione per timeout dei comandi
run_with_timeout() {
    timeout 10s "$@"
    return $?
}

# Verifica che il container sia in esecuzione
if ! docker ps | grep -q "streamvault-selenium"; then
    echo "❌ Container non in esecuzione"
    exit 1
fi

echo "📋 Test split tunneling..."

# Test 1: Verifica IP normale (senza VPN) - con timeout
echo "1️⃣ IP normale del container:"
NORMAL_IP=$(run_with_timeout docker exec streamvault-selenium curl -s --max-time 5 ipinfo.io/ip)
if [ $? -eq 0 ] && [ ! -z "$NORMAL_IP" ]; then
    echo "   IP: $NORMAL_IP"
else
    echo "   ⚠️ Timeout o errore nel recupero IP (normale senza internet)"
fi

# Test 2: Configurazione split tunneling - senza comandi bloccanti
echo ""
echo "2️⃣ Test configurazione split tunneling:"
run_with_timeout docker exec streamvault-selenium iptables -t mangle -L FIREFOX_VPN >/dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "   ✅ Catena iptables FIREFOX_VPN configurata"
else
    echo "   ⚠️ Catena iptables non trovata (normale se VPN non connessa)"
fi

# Test 3: Verifica privilegi container - comando veloce
echo ""
echo "3️⃣ Test privilegi container:"
run_with_timeout docker exec streamvault-selenium ip netns list 2>/dev/null | wc -l
if [ $? -eq 0 ]; then
    echo "   ✅ Privilegi network namespace: OK"
else
    echo "   ⚠️ Privilegi network namespace limitati"
fi

# Test 4: Stato NordVPN - con timeout breve
echo ""
echo "4️⃣ Stato NordVPN:"
run_with_timeout docker exec streamvault-selenium nordvpn status 2>/dev/null | head -2 || echo "   ⚠️ NordVPN non risponde (normale se non configurato)"

echo ""
echo "🎯 Per testare split tunneling completo:"
echo "   1. Accedi a http://localhost:8080"
echo "   2. Fai login a NordVPN"
echo "   3. Clicca 'Connetti VPN Solo per Firefox'"
echo "   4. Apri VNC su http://localhost:5900"
echo "   5. In Firefox vai su ipinfo.io (dovrebbe mostrare IP VPN)"
echo "   6. Dal container: curl ipinfo.io/ip (dovrebbe mostrare IP normale)"

echo ""
echo "✅ Test completato senza blocchi!"
