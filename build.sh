#!/bin/bash
# Script di build e test per TabCast

set -e

echo "=== TabCast Build & Test ==="

# Funzioni di utility
log() {
    echo "[$(date '+%H:%M:%S')] $1"
}

error() {
    echo "[ERROR] $1" >&2
    exit 1
}

# Verifica che Docker sia installato
if ! command -v docker &> /dev/null; then
    error "Docker non trovato. Installa Docker prima di continuare."
fi

if ! command -v docker-compose &> /dev/null; then
    error "Docker Compose non trovato. Installa Docker Compose prima di continuare."
fi

# Parsing argomenti
ACTION=${1:-"build"}

case $ACTION in
    "build")
        log "Building TabCast Docker image..."
        docker-compose build
        log "Build completato!"
        ;;
        
    "run")
        log "Avvio TabCast..."
        docker-compose up -d
        log "TabCast avviato! SRT listener su porta 8888"
        log "Logs: docker-compose logs -f"
        ;;
        
    "stop")
        log "Stop TabCast..."
        docker-compose down
        log "TabCast fermato!"
        ;;
        
    "test")
        log "Test componenti..."
        docker-compose build
        docker-compose run --rm streamvault /app/scripts/test.sh
        ;;
        
    "logs")
        log "Visualizzo logs..."
        docker-compose logs -f
        ;;
        
    "shell")
        log "Accesso shell container..."
        docker-compose exec streamvault /bin/bash
        ;;
        
    "clean")
        log "Pulizia immagini e container..."
        docker-compose down -v --rmi all
        docker system prune -f
        log "Pulizia completata!"
        ;;
        
    "dev")
        log "Modalità sviluppo - mount locale..."
        docker-compose -f docker-compose.yml -f docker-compose.dev.yml up
        ;;
        
    *)
        echo "Uso: $0 [build|run|stop|test|logs|shell|clean|dev]"
        echo ""
        echo "Comandi:"
        echo "  build  - Build dell'immagine Docker"
        echo "  run    - Avvia TabCast in background"
        echo "  stop   - Ferma TabCast"
        echo "  test   - Test componenti del sistema"
        echo "  logs   - Visualizza logs in tempo reale"
        echo "  shell  - Accesso shell al container"
        echo "  clean  - Rimuovi tutto e pulisci"
        echo "  dev    - Modalità sviluppo con mount locale"
        exit 1
        ;;
esac
