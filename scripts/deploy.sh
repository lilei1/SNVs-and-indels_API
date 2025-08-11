#!/bin/bash

# Somatic Variant Detection Pipeline Deployment Script
# This script sets up and deploys the complete pipeline

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="somatic-variant-pipeline"
DOCKER_COMPOSE_FILE="docker/docker-compose.yml"
API_PORT=8000
METRICS_PORT=9090

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    # Check Docker
    if ! command_exists docker; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check Docker Compose
    if ! command_exists docker-compose; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check if Docker daemon is running
    if ! docker info >/dev/null 2>&1; then
        print_error "Docker daemon is not running. Please start Docker first."
        exit 1
    fi
    
    print_success "Prerequisites check passed"
}

# Function to create necessary directories
create_directories() {
    print_status "Creating necessary directories..."
    
    mkdir -p data/jobs
    mkdir -p data/uploads
    mkdir -p data/results
    mkdir -p logs
    mkdir -p config
    mkdir -p workflows
    
    print_success "Directories created"
}

# Function to check DNAnexus configuration
check_dnanexus() {
    print_status "Checking DNAnexus configuration..."
    
    if [ ! -f ~/.dnanexus_config ]; then
        print_warning "DNAnexus configuration file not found at ~/.dnanexus_config"
        print_warning "You may need to run 'dx login' to authenticate with DNAnexus"
    else
        print_success "DNAnexus configuration found"
    fi
}

# Function to build Docker image
build_image() {
    print_status "Building Docker image..."
    
    cd docker
    docker build -t somatic-variant-pipeline:latest .
    cd ..
    
    print_success "Docker image built successfully"
}

# Function to start services
start_services() {
    print_status "Starting services..."
    
    cd docker
    docker-compose up -d
    
    # Wait for services to be ready
    print_status "Waiting for services to be ready..."
    sleep 30
    
    cd ..
    
    print_success "Services started successfully"
}

# Function to check service health
check_health() {
    print_status "Checking service health..."
    
    # Check API health
    if curl -f http://localhost:$API_PORT/health >/dev/null 2>&1; then
        print_success "API is healthy"
    else
        print_error "API health check failed"
        return 1
    fi
    
    # Check if containers are running
    if docker ps | grep -q somatic-variant-api; then
        print_success "API container is running"
    else
        print_error "API container is not running"
        return 1
    fi
    
    print_success "All health checks passed"
}

# Function to show service status
show_status() {
    print_status "Service status:"
    
    cd docker
    docker-compose ps
    cd ..
    
    echo ""
    print_status "Service URLs:"
    echo "  API: http://localhost:$API_PORT"
    echo "  API Docs: http://localhost:$API_PORT/docs"
    echo "  Metrics: http://localhost:$METRICS_PORT"
    echo "  Grafana: http://localhost:3000 (admin/admin)"
}

# Function to stop services
stop_services() {
    print_status "Stopping services..."
    
    cd docker
    docker-compose down
    cd ..
    
    print_success "Services stopped"
}

# Function to show logs
show_logs() {
    print_status "Showing service logs..."
    
    cd docker
    docker-compose logs -f
    cd ..
}

# Function to clean up
cleanup() {
    print_status "Cleaning up..."
    
    cd docker
    docker-compose down -v
    cd ..
    
    # Remove Docker image
    docker rmi somatic-variant-pipeline:latest 2>/dev/null || true
    
    print_success "Cleanup completed"
}

# Function to show help
show_help() {
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Commands:"
    echo "  deploy      Deploy the complete pipeline (default)"
    echo "  start       Start the services"
    echo "  stop        Stop the services"
    echo "  restart     Restart the services"
    echo "  status      Show service status"
    echo "  logs        Show service logs"
    echo "  health      Check service health"
    echo "  cleanup     Clean up all services and data"
    echo "  help        Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 deploy    # Deploy the complete pipeline"
    echo "  $0 start     # Start services"
    echo "  $0 status    # Check service status"
}

# Main deployment function
deploy() {
    print_status "Starting deployment of Somatic Variant Detection Pipeline..."
    
    check_prerequisites
    create_directories
    check_dnanexus
    build_image
    start_services
    
    # Wait a bit for services to stabilize
    sleep 10
    
    if check_health; then
        print_success "Deployment completed successfully!"
        show_status
    else
        print_error "Deployment failed health checks"
        exit 1
    fi
}

# Main script logic
case "${1:-deploy}" in
    deploy)
        deploy
        ;;
    start)
        start_services
        ;;
    stop)
        stop_services
        ;;
    restart)
        stop_services
        sleep 5
        start_services
        ;;
    status)
        show_status
        ;;
    logs)
        show_logs
        ;;
    health)
        check_health
        ;;
    cleanup)
        cleanup
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        print_error "Unknown command: $1"
        show_help
        exit 1
        ;;
esac
