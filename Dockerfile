# Dockerfile basato su Selenium Firefox
FROM selenium/standalone-firefox:latest

USER root

# Imposta modalità A/V per default
ENV SCRIPT_MODE=av

# Installa dipendenze per TabCast + Audio + VPN
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    imagemagick \
    gstreamer1.0-tools \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly \
    gstreamer1.0-alsa \
    python3-gst-1.0 \
    gir1.2-gstreamer-1.0 \
    x11vnc \
    alsa-utils \
    pulseaudio \
    pulseaudio-utils \
    wget \
    curl \
    expect \
    openvpn \
    iproute2 \
    iptables \
    gnupg \
    && rm -rf /var/lib/apt/lists/*

# Copia script di installazione NordVPN
COPY install_nordvpn.sh ./
RUN chmod +x install_nordvpn.sh

# Installazione automatica NordVPN (molto più affidabile di ExpressVPN)
RUN ./install_nordvpn.sh

# Installa dipendenze Python
RUN pip3 install --no-cache-dir \
    "numpy<2.0" \
    "opencv-python-headless==4.8.1.78"

WORKDIR /app

# Copia applicazione
COPY main_pro.py /app/
COPY config/ /app/config/

# Crea directory per dati persistenti
RUN mkdir -p /app/data

# Volume per dati persistenti
VOLUME ["/app/data"]

# Espone porte
EXPOSE 8080 5900 7900 4444

# Comando di avvio
CMD ["python3", "/app/main_pro.py"]
