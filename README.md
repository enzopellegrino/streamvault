# StreamVault - Chrome Tab to SRT Streaming with NordVPN

Un'applicazione Docker **completamente headless** che cattura tab di Chrome/Firefox in modalità fullscreen e li trasmette via SRT (Secure Reliable Transport) verso server esterni come **Wyscout**, con supporto **NordVPN** per split tunneling geografico.

## 🎯 Caratteristiche

- 🎥 **Cattura Firefox** in modalità fullscreen via Selenium
- 📡 **Streaming SRT** in modalità listener O caller verso server esterni (es. Wyscout)
- 🌍 **NordVPN integrato** - Split tunneling per geo-routing automatico
- 🐳 **Completamente containerizzata** - funziona ovunque ci sia Docker
- 🌐 **Pannello controllo web** - gestione VPN e streaming
- ⚡ **Installazione automatica** - NordVPN installato automaticamente dal repository ufficiale
- 🔒 **Supporto Wyscout** preconfigurato
- 🖥️ **VNC integrato** - accesso visuale al browser

## 🚀 Avvio Rapido

### 1. Build dell'applicazione

```bash
# Clona il progetto
git clone https://github.com/enzopellegrino/streamvault.git
cd streamvault

# Build veloce
./build.sh build
```

### 2. Avvio per Wyscout

```bash
# Avvia il container
./build.sh run

# L'applicazione sarà disponibile su:
# - Pannello controllo: http://localhost:8080
# - SRT streaming: porta 8888
# - VNC Firefox: http://localhost:5900 (password: secret)
```

### 3. Login NordVPN

NordVPN viene installato automaticamente durante il build dal repository ufficiale.

```bash
# Accedi all'interfaccia web
open http://localhost:8080

# Nella sezione NordVPN:
# - Inserisci username/email e password del tuo account NordVPN
# - Oppure usa un Access Token
# - Seleziona un paese e connetti
```

**Alternative da terminale:**
```bash
docker exec -it streamvault-selenium nordvpn login
docker exec -it streamvault-selenium nordvpn connect italy
docker exec -it streamvault-selenium nordvpn status
```

4. Configurazione streaming

1. Apri il **pannello di controllo**: http://localhost:8080
2. **[Opzionale]** Login a NordVPN per geo-routing
3. Inserisci l'URL del tab da catturare (es. sito web sportivo)
4. Configura SRT URL: `srt://direct-prod-base.wyscout.com:10080`
5. Clicca **"Avvia Cattura"** e poi **"Avvia Stream"**

## 🌍 Split Tunneling NordVPN

**Funzionalità avanzata**: Solo Firefox utilizza la VPN, tutto il resto del traffico rimane diretto.

### 🎯 **Vantaggi Split Tunneling:**
- ✅ **Performance ottimali**: Solo il traffico streaming passa per VPN
- ✅ **Geo-routing selettivo**: Bypassi restrizioni geografiche solo dove serve
- ✅ **Latenza ridotta**: Il traffico generale non subisce rallentamenti VPN
- ✅ **Sicurezza**: Isola il traffico di streaming dal resto del sistema
- ✅ **Costi ridotti**: Minor utilizzo bandwidth VPN

### � **Come usare:**

1. **Login NordVPN** dall'interfaccia web
2. **Seleziona paese** target per geo-routing  
3. **Clicca "🦊 Connetti VPN Solo per Firefox"** (raccomandato)
4. **Alternative**: "Connetti VPN Completa" per tutto il traffico

### ⚙️ **Tecnologie utilizzate:**
- **Network Namespaces**: Isolamento traffico Firefox
- **iptables rules**: Routing selettivo per processo Firefox
- **NordLynx**: Protocollo VPN ad alte performance
- **Docker privileges**: NET_ADMIN + TUN device access

## 🎮 Pannello di Controllo

L'applicazione include un pannello web intuitivo accessibile su **http://localhost:8080**:

### Sezioni disponibili:
- **Chrome Capture**: Controllo cattura tab browser
- **SRT Streaming**: Configurazione e controllo stream
- **Status**: Monitoraggio tempo reale dello stato

### Controlli:
- ▶️ **Avvia/Ferma Cattura**: Controlla la cattura del tab
- � **Avvia/Ferma Stream**: Controlla lo streaming SRT
- 📊 **Status tempo reale**: Indicatori di stato live

## ⚙️ Configurazione Wyscout

### Configurazione predefinita:
```
URL SRT: srt://direct-prod-base.wyscout.com:10080
Modalità: caller
Bitrate: 2000 kbps
FPS: 30
Latenza: 200ms
```

### Uso con URL specifico:
```bash
# Avvia con URL automatico
docker run --rm -p 8080:8080 -p 8888:8888 
  streamvault-simple "https://your-sports-site.com"
```

## 🛠️ Comandi Build Script

```bash
./build.sh build    # Build dell'immagine Docker
./build.sh run      # Avvia in background
./build.sh stop     # Ferma l'applicazione
./build.sh test     # Test componenti sistema
./build.sh logs     # Visualizza log
./build.sh clean    # Pulizia completa
```

## 🏗️ Architettura Headless

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Docker        │    │  Xvfb Virtual   │    │  Chromium       │
│   Container     │───▶│  Display :99    │───▶│  Fullscreen     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │  Screenshot     │
                       │  Capture Loop   │
                       └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │  GStreamer      │
                       │  H.264 + SRT    │
                       └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   Wyscout       │
                       │   Server        │
                       └─────────────────┘
```

## � Monitoraggio

### API REST (porta 8080):
- `GET /status` - Status applicazione
- `POST /start_capture` - Avvia cattura
- `POST /stop_capture` - Ferma cattura  
- `POST /start_stream` - Avvia streaming
- `POST /stop_stream` - Ferma streaming

### Esempio API:
```bash
# Status
curl http://localhost:8080/status

# Avvia cattura con URL
curl -X POST http://localhost:8080/start_capture 
  -H "Content-Type: application/json" 
  -d '{"url": "https://example.com"}'

# Avvia stream verso Wyscout
curl -X POST http://localhost:8080/start_stream 
  -H "Content-Type: application/json" 
  -d '{"config": {"srt_url": "srt://stadium-prod-base.wyscout.com:10080", "mode": "caller"}}'
```

## 🔧 Troubleshooting

### Container non si avvia:
```bash
# Verifica dipendenze
./build.sh test

# Controlla log
./build.sh logs
```

### Problemi cattura:
- Verifica che l'URL sia accessibile
- Controlla che Xvfb sia attivo nel container
- Verifica log per errori Chromium

### Problemi streaming:
- Testa connettività verso server Wyscout
- Verifica configurazione firewall
- Controlla formato URL SRT

## 🌐 Compatibilità

### Sistemi operativi supportati:
- ✅ **Linux** (qualsiasi distribuzione con Docker)
- ✅ **macOS** (Intel e Apple Silicon)
- ✅ **Windows** (con Docker Desktop)

### Architetture supportate:
- ✅ **x86_64/AMD64**
- ✅ **ARM64** (Apple Silicon, Raspberry Pi)

## 📝 Note Tecniche

- **Risoluzione fissa**: 1920x1080
- **Codec video**: H.264 (x264enc)
- **Container**: MPEG-TS
- **Protocollo**: SRT (Secure Reliable Transport)
- **Latenza tipica**: 200ms
- **Qualità**: Configurabile (500-20000 kbps)

## 🚨 Limitazioni

- Richiede connessione internet stabile
- Latenza minima ~200ms (dipende da rete)
- Supporto audio in sviluppo
- Richiede server SRT compatibile

## 📞 Supporto

Per problemi o domande:
1. Controlla i log: `./build.sh logs`
2. Testa componenti: `./build.sh test`
3. Verifica connettività di rete
4. Consulta documentation GStreamer SRT

## Requisiti

- Docker
- Docker Compose
- Accesso a display X11 (per sviluppo locale)

## Avvio Rapido

### Con Docker Compose

```bash
# Clona il repository
git clone <repository-url>
cd streamvault

# Avvia l'applicazione
docker-compose up --build

# L'applicazione sarà disponibile sulla porta 8888 per SRT
```

### Build manuale Docker

```bash
# Build dell'immagine
docker build -t streamvault .

# Avvio del container
  --name streamvault 
  -e DISPLAY=:99 
  -e SRT_URL="srt://direct-prod-base.wyscout.com:10080" 
  -e TARGET_URL="https://your-stream-site.com" 
  streamvault
```

## Configurazione

### Parametri SRT

- **Modalità**: Listener (server locale) o Caller (client verso server esterno)
- **Server**: Per modalità caller (es. `srt://stadium-prod-base.wyscout.com:10080`)
- **Porta**: 8888 (default per modalità listener)
- **Bitrate**: 2000 kbps (configurabile)
- **Latenza**: 200ms (configurabile)
- **Passphrase**: Opzionale per sicurezza

### Parametri Cattura

- **Risoluzione**: 1920x1080
- **FPS**: 30 (configurabile)
- **Formato**: H.264/MPEG-TS

## Utilizzo

### Interfaccia Grafica

L'applicazione fornisce un'interfaccia PyQt5 con:

1. **Sezione Chrome Capture**:
   - Campo URL (opzionale - usa tab attivo se vuoto)
   - Opzioni FPS e fullscreen
   - Controlli Avvia/Ferma cattura

2. **Sezione SRT Streaming**:
   - Selezione modalità (Listener/Caller)
   - Campo server SRT per modalità caller
   - Configurazione porta locale (modalità listener)
   - Impostazioni bitrate e latenza
   - Passphrase opzionale
   - Controlli Avvia/Ferma stream

3. **Monitoraggio**:
   - Status tempo reale
   - Log dettagliati
   - Indicatori di stato

### Connecting to SRT Stream

#### Modalità Listener (Server locale)
Per ricevere lo stream SRT quando l'app è in modalità listener:

#### FFmpeg
```bash
ffmpeg -f srt -i srt://localhost:8888?mode=caller -c copy output.mp4
```

#### VLC
```
srt://localhost:8888?mode=caller
```

#### OBS Studio
- Aggiungi sorgente "Media Source"
- URL: `srt://localhost:8888?mode=caller`

#### Modalità Caller (Client verso server esterno)
Per inviare lo stream a server esterni come Wyscout:

1. **Configura l'app in modalità Caller**
2. **Inserisci URL server**: `srt://stadium-prod-base.wyscout.com:10080`
3. **Avvia streaming** - l'app si connetterà automaticamente al server

## Architettura

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Chrome Tab    │───▶│  Screen Capture │───▶│  GStreamer SRT  │
│   (Fullscreen)  │    │   (OpenCV/Qt)   │    │   (Listener)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   PyQt5 GUI     │
                       │   (Controls)    │
                       └─────────────────┘
```

### Componenti Principali

- **main.py**: Entry point e coordinamento
- **ui/main_window.py**: Interfaccia grafica PyQt5
- **capture/chrome_capture.py**: Cattura tab Chrome con Selenium
- **streaming/srt_streamer.py**: Streaming SRT con GStreamer

## Sviluppo

### Struttura Directory

```
streamvault/
├── Dockerfile              # Configurazione container
├── docker-compose.yml      # Orchestrazione servizi
├── requirements.txt        # Dipendenze Python
├── main.py                 # Entry point
├── src/
│   ├── ui/
│   │   └── main_window.py  # Interfaccia grafica
│   ├── capture/
│   │   └── chrome_capture.py  # Cattura Chrome
│   └── streaming/
│       └── srt_streamer.py    # Streaming SRT
└── scripts/
    ├── start.sh           # Script avvio
    └── test.sh            # Test componenti
```

### Test Componenti

```bash
# Test all'interno del container
docker exec -it streamvault /app/scripts/test.sh
```

### Debug

Per debug con accesso VNC:

```bash
# Avvia con porta VNC esposta
docker run -p 8888:8888 -p 5900:5900 streamvault

# Connetti con client VNC a localhost:5900
```

## Limitazioni

- Richiede ambiente X11 per cattura schermo
- Chrome necessita di privilegi elevati in container
- Latenza minima dipende da prestazioni hardware
- Supporto audio in sviluppo

## Troubleshooting

### Chrome non si avvia
- Verifica che il container abbia cap_add: SYS_ADMIN
- Controlla shm_size >= 2gb
- Assicurati che seccomp sia disabilitato

### Errori SRT
- Verifica che la porta 8888 sia disponibile
- Controlla firewall e NAT
- Testa connettività con client SRT

### Performance
- Riduci FPS se CPU limitata
- Abbassa bitrate per connessioni lente
- Monitora utilizzo memoria container

## Licenza

MIT License - vedi file LICENSE per dettagli.

## Contributing

1. Fork del repository
2. Crea feature branch
3. Commit modifiche
4. Push al branch
5. Crea Pull Request
