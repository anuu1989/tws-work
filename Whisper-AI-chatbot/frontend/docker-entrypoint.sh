#!/bin/sh

# Docker entrypoint script for frontend
set -e

# Function to create runtime config and replace environment variables
replace_env_vars() {
    echo "Configuring environment variables..."
    
    # Create a runtime config file that can be loaded by the frontend
    if [ -n "$VITE_BACKEND_URL" ]; then
        echo "Setting backend URL to: $VITE_BACKEND_URL"
        
        # Create a config.js file that the frontend can load
        cat > /usr/share/nginx/html/config.js << EOF
window.APP_CONFIG = {
  BACKEND_URL: '${VITE_BACKEND_URL}'
};
EOF
        
        # Inject the config script into index.html before other scripts
        if [ -f "/usr/share/nginx/html/index.html" ]; then
            sed -i 's|<script|<script src="/config.js"></script>\n    <script|' /usr/share/nginx/html/index.html
            echo "Injected config.js into index.html"
        fi
        
        echo "Created runtime config with backend URL: $VITE_BACKEND_URL"
        
        # Also try to replace in JavaScript files as fallback
        echo "Attempting to replace hardcoded URLs in JavaScript files..."
        find /usr/share/nginx/html -name "*.js" -type f -exec sed -i "s|http://localhost:8000|${VITE_BACKEND_URL}|g" {} \;
        
        # List the files we're modifying for debugging
        echo "Modified files:"
        find /usr/share/nginx/html -name "*.js" -type f | head -5
        
    else
        echo "Warning: VITE_BACKEND_URL not set, using default localhost:8000"
        # Create default config
        cat > /usr/share/nginx/html/config.js << EOF
window.APP_CONFIG = {
  BACKEND_URL: 'http://localhost:8000'
};
EOF
    fi
    
    # Replace backend URL in nginx config if provided (for proxying)
    if [ -n "$BACKEND_URL" ]; then
        echo "Setting nginx backend URL to: $BACKEND_URL"
        sed -i "s|backend.whisper-ai-dev.local:8000|${BACKEND_URL#http://}|g" /etc/nginx/nginx.conf
    fi
}

# Function to validate nginx configuration
validate_nginx_config() {
    echo "Validating nginx configuration..."
    nginx -t
    if [ $? -eq 0 ]; then
        echo "Nginx configuration is valid"
    else
        echo "Nginx configuration is invalid"
        exit 1
    fi
}

# Function to setup logging
setup_logging() {
    # Create log directory if it doesn't exist
    mkdir -p /var/log/nginx
    
    # Link nginx logs to stdout/stderr for container logging
    ln -sf /dev/stdout /var/log/nginx/access.log
    ln -sf /dev/stderr /var/log/nginx/error.log
}

# Main execution
main() {
    echo "Starting frontend container..."
    
    # Setup logging
    setup_logging
    
    # Replace environment variables
    replace_env_vars
    
    # Validate nginx configuration
    validate_nginx_config
    
    echo "Frontend container configured successfully"
    
    # Execute the main command
    exec "$@"
}

# Run main function
main "$@"