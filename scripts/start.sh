#!/bin/bash
# Script di avvio semplificato per TabCast Docker

echo "=== Avvio TabCast Headless ==="

# Imposta il display virtuale
export DISPLAY=:99

# Avvia Xvfb (X Virtual Framebuffer)
echo "Avvio Xvfb..."
Xvfb :99 -screen 0 1920x1080x24 -ac +extension GLX +render -noreset &
XVFB_PID=$!

# Attendi che Xvfb sia pronto
sleep 3

# Controlla se Chromium è installato
if ! command -v chromium-browser &> /dev/null; then
    echo "ERRORE: Chromium non trovato!"
    exit 1
fi

# Controlla se chromedriver è installato
if ! command -v chromedriver &> /dev/null; then
    echo "ERRORE: ChromeDriver non trovato!"
    exit 1
fi

# Controlla se GStreamer è installato
if ! command -v gst-launch-1.0 &> /dev/null; then
    echo "ERRORE: GStreamer non trovato!"
    exit 1
fi

# Imposta variabili d'ambiente Python
export PYTHONPATH=/app/src:$PYTHONPATH

# Crea directory necessarie
mkdir -p /app/logs

# Funzione di cleanup
cleanup() {
    echo "Chiusura applicazione..."
    kill $XVFB_PID 2>/dev/null
    exit 0
}

# Gestione segnali
trap cleanup SIGTERM SIGINT

# Avvia l'applicazione Python (versione headless)
echo "Avvio TabCast Headless..."
cd /app
python3 main_headless.py

# Cleanup finale
cleanup
