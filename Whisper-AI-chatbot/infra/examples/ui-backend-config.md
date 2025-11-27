# UI-Backend Configuration Examples

This document provides practical examples for configuring your UI application to communicate with the backend service.

## 🔧 Environment Variables

The UI container receives these environment variables automatically:

```bash
BACKEND_URL=http://backend.whisper-ai-dev.local:8000
PORT=3000
```

## 🌐 Frontend Configuration Examples

### React/Next.js Configuration

```javascript
// config/api.js
const API_BASE_URL = process.env.BACKEND_URL || 'http://localhost:8080';

export const apiConfig = {
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  }
};

// services/api.js
import axios from 'axios';
import { apiConfig } from '../config/api';

const api = axios.create(apiConfig);

export const fetchData = async () => {
  try {
    const response = await api.get('/api/data');
    return response.data;
  } catch (error) {
    console.error('API Error:', error);
    throw error;
  }
};
```

### Vue.js Configuration

```javascript
// plugins/api.js
import axios from 'axios';

const api = axios.create({
  baseURL: process.env.BACKEND_URL || 'http://localhost:8080',
  timeout: 10000,
});

export default api;

// components/DataComponent.vue
<template>
  <div>
    <h1>Data from Backend</h1>
    <div v-if="loading">Loading...</div>
    <div v-else>{{ data }}</div>
  </div>
</template>

<script>
import api from '../plugins/api';

export default {
  data() {
    return {
      data: null,
      loading: true,
    };
  },
  async mounted() {
    try {
      const response = await api.get('/api/data');
      this.data = response.data;
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      this.loading = false;
    }
  },
};
</script>
```

### Angular Configuration

```typescript
// services/api.service.ts
import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../environments/environment';

@Injectable({
  providedIn: 'root'
})
export class ApiService {
  private baseUrl = environment.backendUrl || 'http://localhost:8080';

  constructor(private http: HttpClient) {}

  getData(): Observable<any> {
    return this.http.get(`${this.baseUrl}/api/data`);
  }
}

// environments/environment.ts
export const environment = {
  production: false,
  backendUrl: process.env['BACKEND_URL'] || 'http://localhost:8080'
};
```

## 🐳 Docker Configuration Examples

### UI Dockerfile with Backend Connection

```dockerfile
# Dockerfile for UI
FROM node:18-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html

# Custom nginx config for API proxy
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 3000
CMD ["nginx", "-g", "daemon off;"]
```

### Nginx Configuration for API Proxy

```nginx
# nginx.conf
events {
    worker_connections 1024;
}

http {
    include       /etc/nginx/mime.types;
    default_type  application/octet-stream;

    upstream backend {
        server backend.whisper-ai-dev.local:8080;
    }

    server {
        listen 3000;
        server_name localhost;

        # Serve static files
        location / {
            root /usr/share/nginx/html;
            index index.html index.htm;
            try_files $uri $uri/ /index.html;
        }

        # Proxy API requests to backend
        location /api/ {
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }

        # Health check endpoint
        location /health {
            access_log off;
            return 200 "healthy\n";
            add_header Content-Type text/plain;
        }
    }
}
```

## 🔧 Backend Configuration Examples

### Node.js/Express Backend

```javascript
// server.js
const express = require('express');
const cors = require('cors');

const app = express();
const PORT = process.env.PORT || 8080;

// Middleware
app.use(cors());
app.use(express.json());

// Health check
app.get('/health', (req, res) => {
  res.status(200).json({ status: 'healthy', timestamp: new Date().toISOString() });
});

// API routes
app.get('/api/data', (req, res) => {
  res.json({
    message: 'Hello from backend!',
    timestamp: new Date().toISOString(),
    service: 'backend-service'
  });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`Backend server running on port ${PORT}`);
});
```

### Python/Flask Backend

```python
# app.py
from flask import Flask, jsonify
from flask_cors import CORS
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

PORT = int(os.environ.get('PORT', 8080))

@app.route('/health')
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat()
    })

@app.route('/api/data')
def get_data():
    return jsonify({
        'message': 'Hello from Python backend!',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'backend-service'
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=PORT, debug=False)
```

### Java/Spring Boot Backend

```java
// Application.java
@SpringBootApplication
@RestController
public class BackendApplication {

    public static void main(String[] args) {
        SpringApplication.run(BackendApplication.class, args);
    }

    @GetMapping("/health")
    public Map<String, Object> health() {
        Map<String, Object> response = new HashMap<>();
        response.put("status", "healthy");
        response.put("timestamp", Instant.now().toString());
        return response;
    }

    @GetMapping("/api/data")
    public Map<String, Object> getData() {
        Map<String, Object> response = new HashMap<>();
        response.put("message", "Hello from Java backend!");
        response.put("timestamp", Instant.now().toString());
        response.put("service", "backend-service");
        return response;
    }
}
```

## 🔍 Testing Connectivity

### Frontend Testing

```javascript
// test/api.test.js
describe('Backend Connectivity', () => {
  test('should connect to backend health endpoint', async () => {
    const response = await fetch(`${process.env.BACKEND_URL}/health`);
    expect(response.status).toBe(200);
    
    const data = await response.json();
    expect(data.status).toBe('healthy');
  });

  test('should fetch data from backend API', async () => {
    const response = await fetch(`${process.env.BACKEND_URL}/api/data`);
    expect(response.status).toBe(200);
    
    const data = await response.json();
    expect(data.message).toBeDefined();
  });
});
```

### Manual Testing Commands

```bash
# Test from UI container
curl http://backend.whisper-ai-dev.local:8080/health

# Test API endpoint
curl http://backend.whisper-ai-dev.local:8080/api/data

# Test with headers
curl -H "Content-Type: application/json" \
     http://backend.whisper-ai-dev.local:8080/api/data
```

## 🚀 Deployment Scripts

### Build and Deploy Script

```bash
#!/bin/bash
# deploy-services.sh

set -e

echo "Building and deploying UI and Backend services..."

# Build UI
echo "Building UI..."
cd ui/
docker build -t your-registry/ui:latest .
docker push your-registry/ui:latest

# Build Backend
echo "Building Backend..."
cd ../backend/
docker build -t your-registry/backend:latest .
docker push your-registry/backend:latest

# Update ECS services
echo "Updating ECS services..."
aws ecs update-service \
  --cluster whisper-ai-dev-cluster \
  --service ui-service \
  --force-new-deployment

aws ecs update-service \
  --cluster whisper-ai-dev-cluster \
  --service backend-service \
  --force-new-deployment

echo "Deployment completed!"
```

## 📊 Monitoring and Logging

### Application Logging

```javascript
// logger.js
const winston = require('winston');

const logger = winston.createLogger({
  level: 'info',
  format: winston.format.combine(
    winston.format.timestamp(),
    winston.format.json()
  ),
  transports: [
    new winston.transports.Console(),
  ],
});

// Log backend calls
logger.info('Backend request', {
  url: process.env.BACKEND_URL,
  endpoint: '/api/data',
  timestamp: new Date().toISOString()
});
```

### Health Check Implementation

```javascript
// health.js
const express = require('express');
const router = express.Router();

router.get('/health', async (req, res) => {
  try {
    // Check backend connectivity
    const backendResponse = await fetch(`${process.env.BACKEND_URL}/health`);
    const backendHealthy = backendResponse.ok;

    res.status(backendHealthy ? 200 : 503).json({
      status: backendHealthy ? 'healthy' : 'unhealthy',
      backend: backendHealthy ? 'connected' : 'disconnected',
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    res.status(503).json({
      status: 'unhealthy',
      backend: 'error',
      error: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

module.exports = router;
```

This configuration ensures your UI and backend services can communicate effectively within the ECS cluster using AWS Service Discovery.