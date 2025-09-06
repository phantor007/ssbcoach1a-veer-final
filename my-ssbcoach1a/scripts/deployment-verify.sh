#!/bin/bash
# SSB Coach 1A - Docker Deployment Verification Script
# Validates all configuration and fixes common deployment issues

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🔍 SSB Coach 1A - Final Deployment Verification${NC}"
echo "=================================================="

# Function to check if a service is running
check_service() {
    local service_name=$1
    local port=$2
    
    echo -n "🔌 Checking $service_name... "
    
    if curl -s --max-time 5 "http://localhost:$port/health" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ HEALTHY${NC}"
        return 0
    else
        echo -e "${RED}❌ NOT RESPONDING${NC}"
        return 1
    fi
}

# Function to check MongoDB connection
check_mongodb() {
    echo -n "🍃 Checking MongoDB... "
    
    if docker-compose exec -T mongodb mongosh --eval "db.adminCommand('ping')" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ CONNECTED${NC}"
        
        # Check if database exists
        echo -n "📊 Checking database... "
        if docker-compose exec -T mongodb mongosh ssbcoach1a --eval "db.users.countDocuments()" > /dev/null 2>&1; then
            echo -e "${GREEN}✅ INITIALIZED${NC}"
        else
            echo -e "${YELLOW}⚠️ NOT INITIALIZED${NC}"
        fi
        return 0
    else
        echo -e "${RED}❌ CONNECTION FAILED${NC}"
        return 1
    fi
}

# Function to check Docker Compose status
check_docker_compose() {
    echo -n "🐳 Checking Docker Compose... "
    
    if docker-compose ps | grep -q "Up"; then
        echo -e "${GREEN}✅ RUNNING${NC}"
        return 0
    else
        echo -e "${RED}❌ NOT RUNNING${NC}"
        return 1
    fi
}

# Function to check environment variables
check_environment() {
    echo -n "🔧 Checking environment... "
    
    local missing_vars=()
    
    # Check critical environment variables
    local required_vars=(
        "MONGODB_URI"
        "JWT_SECRET"
        "SESSION_SECRET"
        "NODE_ENV"
    )
    
    for var in "${required_vars[@]}"; do
        if [ -z "${!var}" ] && ! grep -q "^$var=" .env 2>/dev/null; then
            missing_vars+=("$var")
        fi
    done
    
    if [ ${#missing_vars[@]} -eq 0 ]; then
        echo -e "${GREEN}✅ CONFIGURED${NC}"
        return 0
    else
        echo -e "${RED}❌ MISSING: ${missing_vars[*]}${NC}"
        return 1
    fi
}

# Function to fix common issues
fix_common_issues() {
    echo -e "${YELLOW}🔧 Fixing common deployment issues...${NC}"
    
    # Fix 1: Create missing directories
    echo "📁 Creating missing directories..."
    mkdir -p logs
    mkdir -p frontend/logs
    mkdir -p backend/logs
    mkdir -p frontend/public/uploads
    mkdir -p frontend/views/errors
    mkdir -p frontend/views/pages/auth
    mkdir -p frontend/views/dashboard
    chmod 755 logs frontend/logs backend/logs frontend/public/uploads
    
    # Fix 2: Fix file permissions
    echo "🔐 Fixing file permissions..."
    if [ -f "deploy.sh" ]; then
        chmod +x deploy.sh
    fi
    if [ -f "scripts/init-mongo.js" ]; then
        chmod 644 scripts/init-mongo.js
    fi
    
    # Fix 3: Check for localhost in configuration
    echo "🌐 Checking for localhost references..."
    if grep -r "localhost:27017" . --exclude-dir=node_modules --exclude-dir=.git 2>/dev/null | grep -v "MONGODB_URI_LOCAL" | grep -q "localhost"; then
        echo -e "${YELLOW}⚠️ Found localhost references - should use 'mongodb' service name in production${NC}"
    fi
    
    # Fix 4: Validate Docker Compose file
    echo "📋 Validating Docker Compose..."
    if docker-compose config > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Docker Compose file is valid${NC}"
    else
        echo -e "${RED}❌ Docker Compose file has issues${NC}"
        return 1
    fi
    
    echo -e "${GREEN}✅ Common issues fixed${NC}"
}

# Function to show service URLs
show_service_urls() {
    echo -e "${BLUE}🌐 Service URLs:${NC}"
    echo "📱 Frontend:     http://localhost:3000"
    echo "🔧 Backend API:  http://localhost:8000"
    echo "📊 API Docs:     http://localhost:8000/docs"
    echo "🍃 MongoDB:      localhost:27017"
    echo "🔴 Redis:        localhost:6379"
    echo "📈 Grafana:      http://localhost:3001"
    echo "🔍 Kibana:       http://localhost:5601"
    echo ""
}

# Function to show Docker commands
show_docker_commands() {
    echo -e "${BLUE}🐳 Useful Commands:${NC}"
    echo "▶️  Start all:        docker-compose up -d"
    echo "⏹️  Stop all:         docker-compose down"
    echo "🔄 Restart:          docker-compose restart"
    echo "📋 Show status:      docker-compose ps"
    echo "📝 Show logs:        docker-compose logs -f"
    echo "🏗️  Rebuild:          docker-compose up -d --build"
    echo ""
}

# Main verification process
main() {
    local issues=0
    
    # Fix common issues first
    fix_common_issues
    
    # Check environment
    if ! check_environment; then
        issues=$((issues + 1))
        echo -e "${YELLOW}💡 Fix: Copy docker-env-fixed.env to .env and configure${NC}"
    fi
    
    # Check if Docker Compose is running
    if ! check_docker_compose; then
        issues=$((issues + 1))
        echo -e "${YELLOW}💡 Fix: Run 'docker-compose up -d' to start services${NC}"
    else
        # Wait for services to be ready
        echo "⏳ Waiting for services to start..."
        sleep 10
        
        # Check individual services
        if ! check_mongodb; then
            issues=$((issues + 1))
        fi
        
        if ! check_service "Frontend" 3000; then
            issues=$((issues + 1))
        fi
        
        if ! check_service "Backend API" 8000; then
            issues=$((issues + 1))
        fi
    fi
    
    # Show results
    echo ""
    echo "=================================================="
    
    if [ $issues -eq 0 ]; then
        echo -e "${GREEN}🎉 ALL CHECKS PASSED - DEPLOYMENT READY!${NC}"
        echo ""
        show_service_urls
        show_docker_commands
        echo -e "${GREEN}✅ SSB Coach 1A is ready for production!${NC}"
        return 0
    else
        echo -e "${RED}❌ Found $issues issue(s) that need attention${NC}"
        echo ""
        echo -e "${YELLOW}🔧 Common fixes:${NC}"
        echo "1. Copy docker-env-fixed.env to .env"
        echo "2. Run: chmod +x deploy.sh"
        echo "3. Run: ./deploy.sh start"
        echo "4. Check logs: docker-compose logs -f"
        return 1
    fi
}

# Handle script arguments
case "${1:-}" in
    "check")
        main
        ;;
    "fix")
        fix_common_issues
        ;;
    "urls")
        show_service_urls
        ;;
    "help")
        show_docker_commands
        ;;
    *)
        echo "Usage: $0 {check|fix|urls|help}"
        echo ""
        echo "Commands:"
        echo "  check - Run full deployment verification"
        echo "  fix   - Fix common deployment issues"
        echo "  urls  - Show service URLs"
        echo "  help  - Show Docker commands"
        echo ""
        echo "Running full check by default..."
        main
        ;;
esac