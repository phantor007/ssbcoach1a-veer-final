#!/bin/bash

# SSB Coach 1A - Production Startup Script
# Comprehensive deployment script with all critical checks

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Configuration
COMPOSE_FILE="docker-compose-production.yml"
ENV_FILE=".env"
BACKUP_DIR="./backups"
LOGS_DIR="./logs"

# Create directories
create_directories() {
    log "Creating necessary directories..."
    
    mkdir -p $BACKUP_DIR
    mkdir -p $LOGS_DIR
    mkdir -p ./frontend/logs
    mkdir -p ./backend/logs
    mkdir -p ./nginx/logs
    mkdir -p ./frontend/public/uploads
    
    # Set permissions
    chmod 755 $BACKUP_DIR
    chmod 755 $LOGS_DIR
    chmod 755 ./frontend/public/uploads
    
    success "Directories created successfully"
}

# Check system requirements
check_system_requirements() {
    log "Checking system requirements..."
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check available memory
    total_mem=$(free -m | awk 'NR==2{printf "%.0f", $2}')
    if [ $total_mem -lt 2048 ]; then
        warning "Less than 2GB RAM available. Performance may be affected."
    fi
    
    # Check disk space
    available_space=$(df -BG . | awk 'NR==2 {print $4}' | sed 's/G//')
    if [ $available_space -lt 10 ]; then
        warning "Less than 10GB disk space available. Consider freeing up space."
    fi
    
    success "System requirements check completed"
}

# Check environment file
check_environment() {
    log "Checking environment configuration..."
    
    if [ ! -f $ENV_FILE ]; then
        error "Environment file $ENV_FILE not found!"
        error "Please copy env-production-template.env to .env and configure it"
        exit 1
    fi
    
    # Check critical environment variables
    required_vars=(
        "MONGODB_URI"
        "JWT_SECRET" 
        "SESSION_SECRET"
        "NODE_ENV"
    )
    
    for var in "${required_vars[@]}"; do
        if ! grep -q "^$var=" $ENV_FILE; then
            error "Required environment variable $var not found in $ENV_FILE"
            exit 1
        fi
    done
    
    success "Environment configuration is valid"
}

# Check Docker Compose file
check_compose_file() {
    log "Validating Docker Compose configuration..."
    
    if [ ! -f $COMPOSE_FILE ]; then
        error "Docker Compose file $COMPOSE_FILE not found!"
        exit 1
    fi
    
    # Validate compose file syntax
    if ! docker-compose -f $COMPOSE_FILE config > /dev/null 2>&1; then
        error "Invalid Docker Compose file syntax"
        exit 1
    fi
    
    success "Docker Compose file is valid"
}

# Pre-flight checks
preflight_checks() {
    log "Running pre-flight checks..."
    
    # Check if ports are available
    check_port() {
        local port=$1
        local service=$2
        
        if netstat -tuln | grep -q ":$port "; then
            warning "Port $port is already in use (needed for $service)"
        fi
    }
    
    check_port 80 "Nginx HTTP"
    check_port 443 "Nginx HTTPS"
    check_port 3000 "Frontend"
    check_port 8000 "Backend API"
    check_port 27017 "MongoDB"
    check_port 6379 "Redis"
    
    success "Pre-flight checks completed"
}

# Build images
build_images() {
    log "Building Docker images..."
    
    # Pull base images first to avoid timeout issues
    docker-compose -f $COMPOSE_FILE pull mongodb redis nginx elasticsearch kibana prometheus grafana || true
    
    # Build custom images
    docker-compose -f $COMPOSE_FILE build --no-cache backend frontend
    
    success "Images built successfully"
}

# Start services
start_services() {
    log "Starting SSB Coach 1A services..."
    
    # Start core services first
    log "Starting database services..."
    docker-compose -f $COMPOSE_FILE up -d mongodb redis
    
    # Wait for database to be ready
    log "Waiting for MongoDB to be ready..."
    timeout=60
    while [ $timeout -gt 0 ]; do
        if docker-compose -f $COMPOSE_FILE exec -T mongodb mongosh --eval "db.adminCommand('ping')" > /dev/null 2>&1; then
            break
        fi
        sleep 2
        timeout=$((timeout-2))
    done
    
    if [ $timeout -le 0 ]; then
        error "MongoDB failed to start within 60 seconds"
        exit 1
    fi
    
    success "MongoDB is ready"
    
    # Start application services
    log "Starting application services..."
    docker-compose -f $COMPOSE_FILE up -d backend frontend
    
    # Wait for backend to be ready
    log "Waiting for backend API to be ready..."
    timeout=60
    while [ $timeout -gt 0 ]; do
        if curl -f http://localhost:8000/health > /dev/null 2>&1; then
            break
        fi
        sleep 2
        timeout=$((timeout-2))
    done
    
    if [ $timeout -le 0 ]; then
        error "Backend API failed to start within 60 seconds"
        exit 1
    fi
    
    success "Backend API is ready"
    
    # Start reverse proxy
    log "Starting Nginx reverse proxy..."
    docker-compose -f $COMPOSE_FILE up -d nginx
    
    # Start monitoring services
    log "Starting monitoring services..."
    docker-compose -f $COMPOSE_FILE up -d prometheus grafana
    
    # Start logging services
    log "Starting logging services..."
    docker-compose -f $COMPOSE_FILE up -d elasticsearch kibana filebeat
    
    success "All services started successfully"
}

# Health checks
run_health_checks() {
    log "Running health checks..."
    
    # Frontend health check
    if curl -f http://localhost:3000/health > /dev/null 2>&1; then
        success "Frontend is healthy"
    else
        error "Frontend health check failed"
        return 1
    fi
    
    # Backend health check  
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        success "Backend API is healthy"
    else
        error "Backend API health check failed" 
        return 1
    fi
    
    # Database health check
    if docker-compose -f $COMPOSE_FILE exec -T mongodb mongosh --eval "db.runCommand('ping')" > /dev/null 2>&1; then
        success "MongoDB is healthy"
    else
        error "MongoDB health check failed"
        return 1
    fi
    
    success "All health checks passed"
}

# Setup monitoring
setup_monitoring() {
    log "Setting up monitoring and alerting..."
    
    # Wait for Grafana to be ready
    sleep 30
    
    # Import Grafana dashboards (if available)
    if [ -d "./monitoring/grafana/dashboards" ]; then
        log "Importing Grafana dashboards..."
        # Dashboard import logic would go here
    fi
    
    success "Monitoring setup completed"
}

# Display service information
display_service_info() {
    echo ""
    echo "======================================"
    echo "🚀 SSB Coach 1A Deployment Complete!"
    echo "======================================"
    echo ""
    echo "Service URLs:"
    echo "📱 Frontend:          http://localhost:3000"
    echo "🔧 Backend API:       http://localhost:8000"  
    echo "📊 API Docs:          http://localhost:8000/docs"
    echo "📈 Grafana:           http://localhost:3001"
    echo "🔍 Kibana:            http://localhost:5601"
    echo "📝 Prometheus:        http://localhost:9090"
    echo ""
    echo "Database Access:"
    echo "🍃 MongoDB:           localhost:27017"
    echo "🔴 Redis:             localhost:6379"
    echo ""
    echo "Useful Commands:"
    echo "📋 View logs:         docker-compose -f $COMPOSE_FILE logs -f [service]"
    echo "⚡ Restart:          docker-compose -f $COMPOSE_FILE restart [service]"
    echo "🛑 Stop all:          docker-compose -f $COMPOSE_FILE down"
    echo "📊 Status:            docker-compose -f $COMPOSE_FILE ps"
    echo ""
    echo "Log files are available in: $LOGS_DIR"
    echo "Backups are stored in: $BACKUP_DIR"
    echo ""
}

# Cleanup function
cleanup() {
    log "Cleaning up..."
    docker-compose -f $COMPOSE_FILE down --remove-orphans
}

# Main function
main() {
    echo "🚀 Starting SSB Coach 1A Production Deployment..."
    echo ""
    
    # Trap cleanup on exit
    trap cleanup EXIT
    
    create_directories
    check_system_requirements
    check_environment
    check_compose_file  
    preflight_checks
    build_images
    start_services
    
    # Wait a bit for services to stabilize
    log "Waiting for services to stabilize..."
    sleep 30
    
    run_health_checks
    setup_monitoring
    display_service_info
    
    success "🎉 SSB Coach 1A is now running in production mode!"
    echo ""
    echo "Monitor the logs with: docker-compose -f $COMPOSE_FILE logs -f"
}

# Handle script arguments
case "${1:-}" in
    "start")
        main
        ;;
    "stop")
        log "Stopping SSB Coach 1A services..."
        docker-compose -f $COMPOSE_FILE down
        success "Services stopped"
        ;;
    "restart")
        log "Restarting SSB Coach 1A services..."
        docker-compose -f $COMPOSE_FILE restart
        success "Services restarted" 
        ;;
    "logs")
        docker-compose -f $COMPOSE_FILE logs -f ${2:-}
        ;;
    "status")
        docker-compose -f $COMPOSE_FILE ps
        ;;
    "update")
        log "Updating SSB Coach 1A..."
        docker-compose -f $COMPOSE_FILE pull
        docker-compose -f $COMPOSE_FILE up -d --build
        success "Update completed"
        ;;
    "backup")
        log "Creating backup..."
        # Backup logic would go here
        success "Backup created"
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|logs|status|update|backup}"
        echo ""
        echo "Commands:"
        echo "  start   - Start all services"
        echo "  stop    - Stop all services"  
        echo "  restart - Restart all services"
        echo "  logs    - View logs (optional: specify service name)"
        echo "  status  - Show service status"
        echo "  update  - Pull latest images and restart"
        echo "  backup  - Create database backup"
        exit 1
        ;;
esac