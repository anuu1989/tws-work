#!/bin/sh

# Docker entrypoint script for backend
set -e

# Function to setup environment
setup_environment() {
    echo "Setting up backend environment..."
    
    # Set default values if not provided
    export NODE_ENV=${NODE_ENV:-production}
    export PORT=${PORT:-8000}
    export LOG_LEVEL=${LOG_LEVEL:-info}
    
    echo "Environment: $NODE_ENV"
    echo "Port: $PORT"
    echo "Log Level: $LOG_LEVEL"
}

# Function to validate environment
validate_environment() {
    echo "Validating environment configuration..."
    
    # Check if required environment variables are set
    if [ -z "$PORT" ]; then
        echo "Warning: PORT not set, using default 8000"
        export PORT=8000
    fi
    
    # Validate port number
    if ! echo "$PORT" | grep -qE '^[0-9]+$'; then
        echo "Error: PORT must be a number"
        exit 1
    fi
    
    if [ "$PORT" -lt 1 ] || [ "$PORT" -gt 65535 ]; then
        echo "Error: PORT must be between 1 and 65535"
        exit 1
    fi
    
    echo "Environment validation completed"
}

# Function to setup logging
setup_logging() {
    echo "Setting up logging..."
    
    # Check if logs directory exists (should be created in Dockerfile)
    if [ ! -d "/app/logs" ]; then
        echo "Warning: logs directory not found"
    fi
    
    if [ ! -f "/app/logs/app.log" ]; then
        echo "Warning: log file not found"
    fi
    
    echo "Logging configured"
}

# Function to wait for dependencies
wait_for_dependencies() {
    echo "Checking dependencies..."
    
    # Add any dependency checks here (database, external services, etc.)
    # For now, just a simple delay to ensure other services are ready
    sleep 2
    
    echo "Dependencies check completed"
}

# Function to run health check
run_health_check() {
    echo "Running initial health check..."
    
    # Start the application in background for health check
    timeout 10s npm start &
    APP_PID=$!
    
    # Wait a moment for the app to start
    sleep 3
    
    # Check if the application is responding
    if curl -f http://localhost:$PORT/health >/dev/null 2>&1; then
        echo "Health check passed"
        kill $APP_PID 2>/dev/null || true
        wait $APP_PID 2>/dev/null || true
    else
        echo "Health check failed"
        kill $APP_PID 2>/dev/null || true
        wait $APP_PID 2>/dev/null || true
        exit 1
    fi
}

# Main execution
main() {
    echo "Starting backend container..."
    
    # Setup environment
    setup_environment
    
    # Validate environment
    validate_environment
    
    # Setup logging
    setup_logging
    
    # Wait for dependencies
    wait_for_dependencies
    
    echo "Backend container configured successfully"
    
    # Execute the main command
    exec "$@"
}

# Run main function
main "$@"