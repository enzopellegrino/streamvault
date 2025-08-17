#!/bin/bash
# Script per testare i componenti del sistema

echo "=== Test Componenti TabCast ==="

# Test Xvfb
echo "1. Test Xvfb..."
if command -v Xvfb &> /dev/null; then
    echo "✓ Xvfb trovato"
else
    echo "✗ Xvfb non trovato"
fi

# Test Chromium
echo "2. Test Chromium Browser..."
if command -v chromium-browser &> /dev/null; then
    echo "✓ Chromium Browser trovato"
    chromium-browser --version
else
    echo "✗ Chromium Browser non trovato"
fi

# Test ChromeDriver
echo "3. Test ChromeDriver..."
if command -v chromedriver &> /dev/null; then
    echo "✓ ChromeDriver trovato"
    chromedriver --version
else
    echo "✗ ChromeDriver non trovato"
fi

# Test GStreamer
echo "4. Test GStreamer..."
if command -v gst-launch-1.0 &> /dev/null; then
    echo "✓ GStreamer trovato"
    gst-launch-1.0 --version
else
    echo "✗ GStreamer non trovato"
fi

# Test Python e dipendenze
echo "5. Test Python..."
python3 --version

echo "6. Test dipendenze Python..."
python3 -c "
try:
    import PyQt5
    print('✓ PyQt5 disponibile')
except ImportError:
    print('✗ PyQt5 non disponibile')

try:
    import cv2
    print('✓ OpenCV disponibile')
except ImportError:
    print('✗ OpenCV non disponibile')

try:
    import numpy
    print('✓ NumPy disponibile')
except ImportError:
    print('✗ NumPy non disponibile')

try:
    import selenium
    print('✓ Selenium disponibile')
except ImportError:
    print('✗ Selenium non disponibile')
"

echo "=== Test completato ==="
