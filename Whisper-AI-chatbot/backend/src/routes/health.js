const express = require('express');
const router = express.Router();
const logger = require('../utils/logger');

// Health check endpoint
router.get('/', (req, res) => {
  const healthCheck = {
    status: 'healthy',
    timestamp: new Date().toISOString(),
    uptime: process.uptime(),
    environment: process.env.NODE_ENV || 'development',
    version: '1.0.0',
    memory: {
      used: Math.round(process.memoryUsage().heapUsed / 1024 / 1024 * 100) / 100,
      total: Math.round(process.memoryUsage().heapTotal / 1024 / 1024 * 100) / 100,
      external: Math.round(process.memoryUsage().external / 1024 / 1024 * 100) / 100
    },
    cpu: {
      usage: process.cpuUsage()
    }
  };

  logger.info('Health check requested', { 
    ip: req.ip, 
    userAgent: req.get('User-Agent'),
    uptime: healthCheck.uptime 
  });

  res.status(200).json(healthCheck);
});

// Readiness check endpoint
router.get('/ready', (req, res) => {
  // Add any readiness checks here (database connections, external services, etc.)
  const readinessCheck = {
    status: 'ready',
    timestamp: new Date().toISOString(),
    checks: {
      database: 'ok', // Placeholder - implement actual database check
      externalServices: 'ok' // Placeholder - implement actual service checks
    }
  };

  res.status(200).json(readinessCheck);
});

// Liveness check endpoint
router.get('/live', (req, res) => {
  res.status(200).json({
    status: 'alive',
    timestamp: new Date().toISOString()
  });
});

module.exports = router;