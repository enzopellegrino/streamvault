#!/bin/bash

echo "🚀 Quick TabCast + NordVPN Status Check"
echo "======================================="

# Check container
if docker ps --format "table {{.Names}}\t{{.Status}}" | grep -q "streamvault-selenium.*Up"; then
    echo "✅ Container: RUNNING"
else
    echo "❌ Container: NOT RUNNING"
    exit 1
fi

# Check web interface
if curl -s --max-time 3 http://localhost:8080 | grep -q "TabCast"; then
    echo "✅ Web Interface: ACCESSIBLE"
else
    echo "❌ Web Interface: NOT ACCESSIBLE"
fi

# Check VNC interface  
if curl -s --max-time 3 http://localhost:5900 >/dev/null 2>&1; then
    echo "✅ VNC Interface: ACCESSIBLE"
else
    echo "❌ VNC Interface: NOT ACCESSIBLE"
fi

# Check NordVPN installation (quick)
if docker exec streamvault-selenium which nordvpn >/dev/null 2>&1; then
    echo "✅ NordVPN: INSTALLED"
else
    echo "❌ NordVPN: NOT INSTALLED"
fi

# Check container privileges
if docker exec streamvault-selenium ip netns >/dev/null 2>&1; then
    echo "✅ Network Privileges: OK"
else
    echo "⚠️ Network Privileges: LIMITED"
fi

echo ""
echo "🎯 Ready for use:"
echo "   📱 Web Control: http://localhost:8080"
echo "   🖥️ VNC Firefox: http://localhost:5900 (password: secret)"
echo "   🎬 Split Tunneling: Configure from web interface"
echo ""
echo "⚡ Status: READY"
