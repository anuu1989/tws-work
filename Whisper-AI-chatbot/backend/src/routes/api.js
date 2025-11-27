const express = require('express');
const router = express.Router();
const logger = require('../utils/logger');

// Sample data endpoint
router.get('/data', (req, res) => {
  logger.info('Data endpoint requested', { ip: req.ip });

  const sampleData = {
    message: 'Hello from Whisper AI Backend!',
    timestamp: new Date().toISOString(),
    service: 'backend-service',
    environment: process.env.NODE_ENV || 'development',
    data: {
      users: [
        { id: 1, name: 'John Doe', email: 'john@example.com' },
        { id: 2, name: 'Jane Smith', email: 'jane@example.com' }
      ],
      stats: {
        totalRequests: Math.floor(Math.random() * 1000),
        activeUsers: Math.floor(Math.random() * 100),
        systemLoad: Math.random().toFixed(2)
      }
    }
  };

  res.json(sampleData);
});

// Echo endpoint for testing
router.post('/echo', (req, res) => {
  logger.info('Echo endpoint requested', { 
    ip: req.ip, 
    bodySize: JSON.stringify(req.body).length 
  });

  res.json({
    message: 'Echo response',
    timestamp: new Date().toISOString(),
    receivedData: req.body,
    headers: {
      'content-type': req.get('Content-Type'),
      'user-agent': req.get('User-Agent')
    }
  });
});

// Status endpoint
router.get('/status', (req, res) => {
  const status = {
    service: 'whisper-ai-backend',
    version: '1.0.0',
    status: 'running',
    timestamp: new Date().toISOString(),
    environment: process.env.NODE_ENV || 'development',
    uptime: process.uptime(),
    pid: process.pid,
    platform: process.platform,
    nodeVersion: process.version
  };

  res.json(status);
});

// Configuration endpoint (non-sensitive data only)
router.get('/config', (req, res) => {
  const config = {
    environment: process.env.NODE_ENV || 'development',
    port: process.env.PORT || 8000,
    logLevel: process.env.LOG_LEVEL || 'info',
    features: {
      cors: true,
      compression: true,
      helmet: true,
      logging: true
    },
    limits: {
      jsonPayload: '10mb',
      urlEncoded: '10mb'
    }
  };

  res.json(config);
});

// Error testing endpoint (for development/testing only)
router.get('/error', (req, res, next) => {
  if (process.env.NODE_ENV === 'production') {
    return res.status(404).json({ error: 'Not found' });
  }

  const error = new Error('Test error endpoint');
  error.status = 500;
  next(error);
});

module.exports = router;