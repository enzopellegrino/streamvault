# Dockerfile basato su Selenium Firefox
FROM selenium/standalone-firefox:latest

USER root

# Imposta modalità A/V per default
ENV SCRIPT_MODE=av

# Installa dipendenze per TabCast + Audio + VPN + noVNC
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
    supervisor \
    fluxbox \
    novnc \
    websockify \
    xdotool \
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
COPY improved_interface.html /app/
COPY config/ /app/config/

# Configura supervisord per gestire tutti i servizi
RUN mkdir -p /etc/supervisor/conf.d
COPY supervisord.conf /etc/supervisor/conf.d/

# Disabilita il file selenium.conf conflittuale dall'immagine base Selenium
RUN mv /etc/supervisor/conf.d/selenium.conf /etc/supervisor/conf.d/selenium.conf.disabled 2>/dev/null || true

# Configura noVNC
RUN ln -s /usr/share/novnc/vnc.html /usr/share/novnc/index.html

# Crea directory per dati persistenti
RUN mkdir -p /app/data
RUN mkdir -p /var/lib/nordvpn
RUN mkdir -p /home/seluser/.config/nordvpn
RUN chown -R seluser:seluser /home/seluser/.config

# Configura Fluxbox per prestazioni video ottimali
RUN mkdir -p /home/seluser/.fluxbox /root/.fluxbox

# Configurazione Fluxbox per streaming professionale
RUN echo "session.screen0.workspaces: 1" > /root/.fluxbox/init && \
    echo "session.screen0.toolbar.visible: false" >> /root/.fluxbox/init && \
    echo "session.screen0.tabs.enabled: false" >> /root/.fluxbox/init && \
    echo "session.screen0.slit.enabled: false" >> /root/.fluxbox/init && \
    echo "session.screen0.overlay: false" >> /root/.fluxbox/init && \
    echo "session.screen0.fullMaximization: true" >> /root/.fluxbox/init && \
    echo "session.screen0.defaultDeco: NONE" >> /root/.fluxbox/init && \
    echo "session.screen0.focusModel: ClickFocus" >> /root/.fluxbox/init && \
    echo "session.screen0.windowPlacement: RowSmartPlacement" >> /root/.fluxbox/init && \
    echo "session.screen0.rowPlacementDirection: LeftToRight" >> /root/.fluxbox/init && \
    echo "session.screen0.colPlacementDirection: TopToBottom" >> /root/.fluxbox/init

# Keys per Fluxbox ottimizzato
RUN echo "OnDesktop Mouse1 :HideMenus" > /root/.fluxbox/keys && \
    echo "OnDesktop Mouse2 :RootMenu" >> /root/.fluxbox/keys && \
    echo "OnDesktop Mouse3 :WorkspaceMenu" >> /root/.fluxbox/keys

# Copia configurazione anche per seluser
RUN cp -r /root/.fluxbox/* /home/seluser/.fluxbox/ 2>/dev/null || true
RUN chown -R seluser:seluser /home/seluser/.fluxbox

# Volume per dati persistenti
VOLUME ["/app/data", "/var/lib/nordvpn", "/home/seluser/.config/nordvpn", "/home/seluser/.mozilla"]

# Espone porte
EXPOSE 8080 5900 7900 4444

# Script di avvio che gestisce tutti i servizi
COPY start_services.sh /app/
RUN chmod +x /app/start_services.sh

# Comando di avvio
CMD ["/app/start_services.sh"]
