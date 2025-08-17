# 🎯 StreamVault per Wyscout - Guida di Utilizzo

## URL SRT Wyscout Corretto ✅
```
srt://direct-prod-base.wyscout.com:10080
```

## 🚀 Avvio Rapido

### 1. Avvia l'applicazione
```bash
./build.sh run
```

### 2. Accedi al pannello di controllo
```
http://localhost:8080
```

### 3. Configurazione streaming
- **URL Tab**: Inserisci l'URL della pagina da catturare
- **URL SRT**: `srt://direct-prod-base.wyscout.com:10080` (preconfigurato)
- **Modalità**: caller (automatica)

## 📝 Esempio di utilizzo

### Test con video di esempio:
1. URL Tab: `https://www.youtube.com/watch?v=dQw4w9WgXcQ`
2. Clicca "Avvia Cattura"
3. Clicca "Avvia Stream"
4. Verifica lo status: entrambi dovrebbero essere 🟢

### Test API diretta:
```bash
# Avvia cattura
curl -X POST http://localhost:8080/start_capture \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'

# Avvia stream verso Wyscout
curl -X POST http://localhost:8080/start_stream \
  -H "Content-Type: application/json" \
  -d '{"config": {"srt_url": "srt://direct-prod-base.wyscout.com:10080", "mode": "caller"}}'

# Verifica status
curl http://localhost:8080/status
```

## 🔧 Parametri di streaming

### Configurazione ottimale per Wyscout:
- **Risoluzione**: 1920x1080
- **FPS**: 30
- **Bitrate**: 2000 kbps
- **Codec**: H.264
- **Container**: MPEG-TS
- **Latenza**: 200ms

## ✅ Test di connettività

### Verifica connessione Wyscout:
```bash
# Test ping al server
ping direct-prod-base.wyscout.com

# Test porta 10080 (richiede telnet)
telnet direct-prod-base.wyscout.com 10080
```

## 🐛 Troubleshooting

### Problemi comuni:

1. **ChromeDriver error**:
   - Normale durante i primi tentativi
   - Riprova dopo qualche secondo

2. **Stream non si connette**:
   - Verifica che il server Wyscout sia raggiungibile
   - Controlla firewall locale
   - Verifica URL SRT

3. **Cattura non funziona**:
   - Attendi che Xvfb si stabilizzi (3-5 secondi)
   - Verifica che l'URL sia accessibile

### Log utili:
```bash
# Visualizza log completi
./build.sh logs

# Status applicazione
curl http://localhost:8080/status
```

## 📊 Pipeline video

```
Browser Tab → Screenshot → H.264 Encode → MPEG-TS → SRT → Wyscout Server
     ↓            ↓           ↓            ↓         ↓
  Chromium    OpenCV/PIL   x264enc     mpegtsmux  srtsink
```

## 🔐 Note di sicurezza

- Il container non richiede privilegi elevati
- Nessun dato viene salvato localmente
- Connessione diretta verso Wyscout via SRT
- Log minimali per privacy

## 📈 Monitoring

### Metriche disponibili via API:
- Status cattura (attiva/inattiva)
- Status streaming (attivo/inattivo)
- Configurazione corrente
- Eventuali errori

### Esempio risposta status:
```json
{
  "capture_active": true,
  "stream_active": true,
  "is_running": true,
  "config": {
    "srt_url": "srt://direct-prod-base.wyscout.com:10080",
    "mode": "caller",
    "bitrate": 2000,
    "fps": 30,
    "latency": 200
  }
}
```

## 🎬 Pronto per la produzione!

L'applicazione è ora configurata correttamente per Wyscout con:
- ✅ URL server corretto
- ✅ Modalità caller attiva
- ✅ Parametri ottimizzati
- ✅ Interfaccia web funzionante
- ✅ API REST completa
