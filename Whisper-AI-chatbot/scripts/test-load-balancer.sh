#!/bin/bash

# Load Balancer Testing Script
# This script tests the load balancer setup in both local and AWS environments

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
LOCAL_API_URL="http://localhost:8000"
LOCAL_STATS_URL="http://localhost:8404/stats"
HEALTH_ENDPOINT="/api/v1/health"

echo -e "${GREEN}🔧 Load Balancer Testing Script${NC}"
echo "=================================="

# Function to test endpoint
test_endpoint() {
    local url=$1
    local description=$2
    local expected_status=${3:-200}
    
    echo -n "Testing $description... "
    
    if response=$(curl -s -w "%{http_code}" -o /tmp/response "$url" 2>/dev/null); then
        status_code="${response: -3}"
        if [ "$status_code" = "$expected_status" ]; then
            echo -e "${GREEN}✓ OK (HTTP $status_code)${NC}"
            return 0
        else
            echo -e "${RED}✗ FAIL (HTTP $status_code, expected $expected_status)${NC}"
            return 1
        fi
    else
        echo -e "${RED}✗ FAIL (Connection error)${NC}"
        return 1
    fi
}

# Function to test load balancing
test_load_balancing() {
    echo -e "\n${YELLOW}Testing Load Balancing Distribution${NC}"
    echo "-----------------------------------"
    
    local url="$LOCAL_API_URL$HEALTH_ENDPOINT"
    local requests=20
    
    echo "Sending $requests requests to test distribution..."
    
    # Create temporary file for responses
    temp_file=$(mktemp)
    
    for i in $(seq 1 $requests); do
        curl -s -H "X-Request-ID: $i" "$url" >> "$temp_file" 2>/dev/null || true
        echo -n "."
    done
    echo ""
    
    # Analyze responses (this would need to be customized based on your health endpoint response)
    if [ -s "$temp_file" ]; then
        echo -e "${GREEN}✓ Load balancing test completed${NC}"
        echo "Response analysis:"
        sort "$temp_file" | uniq -c | head -5
    else
        echo -e "${RED}✗ Load balancing test failed${NC}"
    fi
    
    rm -f "$temp_file"
}

# Function to test rate limiting
test_rate_limiting() {
    echo -e "\n${YELLOW}Testing Rate Limiting${NC}"
    echo "---------------------"
    
    local url="$LOCAL_API_URL$HEALTH_ENDPOINT"
    local rapid_requests=25
    
    echo "Sending $rapid_requests rapid requests to test rate limiting..."
    
    local success_count=0
    local rate_limited_count=0
    
    for i in $(seq 1 $rapid_requests); do
        response=$(curl -s -w "%{http_code}" -o /dev/null "$url" 2>/dev/null || echo "000")
        status_code="${response: -3}"
        
        if [ "$status_code" = "200" ]; then
            ((success_count++))
        elif [ "$status_code" = "429" ] || [ "$status_code" = "503" ]; then
            ((rate_limited_count++))
        fi
        
        echo -n "."
        sleep 0.1
    done
    echo ""
    
    echo "Results:"
    echo "  Successful requests: $success_count"
    echo "  Rate limited requests: $rate_limited_count"
    
    if [ $rate_limited_count -gt 0 ]; then
        echo -e "${GREEN}✓ Rate limiting is working${NC}"
    else
        echo -e "${YELLOW}⚠ Rate limiting may not be configured or threshold not reached${NC}"
    fi
}

# Function to check HAProxy stats
check_haproxy_stats() {
    echo -e "\n${YELLOW}Checking HAProxy Statistics${NC}"
    echo "---------------------------"
    
    if curl -s "$LOCAL_STATS_URL" > /tmp/haproxy_stats.html 2>/dev/null; then
        echo -e "${GREEN}✓ HAProxy stats accessible at $LOCAL_STATS_URL${NC}"
        
        # Extract some basic stats (this is a simple example)
        if command -v grep >/dev/null 2>&1; then
            echo "Backend server status:"
            grep -o 'backend-[12].*UP\|backend-[12].*DOWN' /tmp/haproxy_stats.html | head -5 || echo "  (Could not parse server status)"
        fi
        
        rm -f /tmp/haproxy_stats.html
    else
        echo -e "${RED}✗ HAProxy stats not accessible${NC}"
    fi
}

# Function to test AWS endpoints (if provided)
test_aws_endpoints() {
    if [ -n "$AWS_ALB_URL" ]; then
        echo -e "\n${YELLOW}Testing AWS Load Balancer${NC}"
        echo "-------------------------"
        
        test_endpoint "https://$AWS_ALB_URL$HEALTH_ENDPOINT" "AWS Backend Health Check"
        test_endpoint "https://$AWS_ALB_URL/" "AWS Frontend" 200
        
        # Test internal ALB if URL provided
        if [ -n "$AWS_INTERNAL_ALB_URL" ]; then
            echo -e "\n${YELLOW}Testing AWS Internal Load Balancer${NC}"
            echo "-----------------------------------"
            test_endpoint "https://$AWS_INTERNAL_ALB_URL$HEALTH_ENDPOINT" "AWS Internal Backend Health Check"
        fi
    else
        echo -e "\n${YELLOW}AWS Load Balancer Testing${NC}"
        echo "-------------------------"
        echo "Set AWS_ALB_URL environment variable to test AWS endpoints"
        echo "Example: export AWS_ALB_URL=your-alb-dns-name.us-east-1.elb.amazonaws.com"
    fi
}

# Main testing flow
main() {
    local test_type=${1:-"local"}
    
    case $test_type in
        "local")
            echo "Testing local development environment..."
            echo ""
            
            # Basic connectivity tests
            test_endpoint "$LOCAL_API_URL$HEALTH_ENDPOINT" "Backend Health Check"
            test_endpoint "$LOCAL_STATS_URL" "HAProxy Stats Page"
            
            # Advanced tests
            test_load_balancing
            test_rate_limiting
            check_haproxy_stats
            ;;
            
        "aws")
            echo "Testing AWS production environment..."
            echo ""
            test_aws_endpoints
            ;;
            
        "all")
            echo "Testing both local and AWS environments..."
            echo ""
            main "local"
            echo ""
            main "aws"
            ;;
            
        *)
            echo "Usage: $0 [local|aws|all]"
            echo ""
            echo "Options:"
            echo "  local  - Test local Docker Compose setup (default)"
            echo "  aws    - Test AWS load balancer (requires AWS_ALB_URL env var)"
            echo "  all    - Test both environments"
            echo ""
            echo "Environment variables:"
            echo "  AWS_ALB_URL          - AWS ALB DNS name for testing"
            echo "  AWS_INTERNAL_ALB_URL - AWS Internal ALB DNS name for testing"
            exit 1
            ;;
    esac
}

# Check dependencies
check_dependencies() {
    local missing_deps=()
    
    if ! command -v curl >/dev/null 2>&1; then
        missing_deps+=("curl")
    fi
    
    if [ ${#missing_deps[@]} -ne 0 ]; then
        echo -e "${RED}Missing dependencies: ${missing_deps[*]}${NC}"
        echo "Please install the missing dependencies and try again."
        exit 1
    fi
}

# Run the script
check_dependencies
main "$@"

echo ""
echo -e "${GREEN}🎉 Load balancer testing completed!${NC}"
echo ""
echo "Next steps:"
echo "1. Check HAProxy stats at: $LOCAL_STATS_URL"
echo "2. Monitor application logs: docker-compose logs -f"
echo "3. For AWS testing, set AWS_ALB_URL and run: $0 aws"