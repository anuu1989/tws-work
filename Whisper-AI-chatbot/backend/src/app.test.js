const request = require('supertest');
const app = require('./index');

describe('Backend API Tests', () => {
  describe('GET /', () => {
    it('should return API information', async () => {
      const response = await request(app)
        .get('/')
        .expect(200);

      expect(response.body).toHaveProperty('message');
      expect(response.body).toHaveProperty('version');
      expect(response.body).toHaveProperty('timestamp');
      expect(response.body.message).toBe('Whisper AI Backend API');
    });
  });

  describe('GET /health', () => {
    it('should return health status', async () => {
      const response = await request(app)
        .get('/health')
        .expect(200);

      expect(response.body).toHaveProperty('status', 'healthy');
      expect(response.body).toHaveProperty('timestamp');
      expect(response.body).toHaveProperty('uptime');
      expect(response.body).toHaveProperty('memory');
    });
  });

  describe('GET /health/ready', () => {
    it('should return readiness status', async () => {
      const response = await request(app)
        .get('/health/ready')
        .expect(200);

      expect(response.body).toHaveProperty('status', 'ready');
      expect(response.body).toHaveProperty('checks');
    });
  });

  describe('GET /health/live', () => {
    it('should return liveness status', async () => {
      const response = await request(app)
        .get('/health/live')
        .expect(200);

      expect(response.body).toHaveProperty('status', 'alive');
    });
  });

  describe('GET /api/data', () => {
    it('should return sample data', async () => {
      const response = await request(app)
        .get('/api/data')
        .expect(200);

      expect(response.body).toHaveProperty('message');
      expect(response.body).toHaveProperty('service', 'backend-service');
      expect(response.body).toHaveProperty('data');
      expect(response.body.data).toHaveProperty('users');
      expect(response.body.data).toHaveProperty('stats');
    });
  });

  describe('POST /api/echo', () => {
    it('should echo the request data', async () => {
      const testData = { test: 'data', number: 123 };
      
      const response = await request(app)
        .post('/api/echo')
        .send(testData)
        .expect(200);

      expect(response.body).toHaveProperty('message', 'Echo response');
      expect(response.body).toHaveProperty('receivedData');
      expect(response.body.receivedData).toEqual(testData);
    });
  });

  describe('GET /api/status', () => {
    it('should return service status', async () => {
      const response = await request(app)
        .get('/api/status')
        .expect(200);

      expect(response.body).toHaveProperty('service', 'whisper-ai-backend');
      expect(response.body).toHaveProperty('version', '1.0.0');
      expect(response.body).toHaveProperty('status', 'running');
      expect(response.body).toHaveProperty('uptime');
    });
  });

  describe('GET /api/config', () => {
    it('should return configuration information', async () => {
      const response = await request(app)
        .get('/api/config')
        .expect(200);

      expect(response.body).toHaveProperty('environment');
      expect(response.body).toHaveProperty('features');
      expect(response.body).toHaveProperty('limits');
    });
  });

  describe('GET /nonexistent', () => {
    it('should return 404 for non-existent routes', async () => {
      const response = await request(app)
        .get('/nonexistent')
        .expect(404);

      expect(response.body).toHaveProperty('error', 'Not Found');
    });
  });

  describe('Error handling', () => {
    it('should handle errors gracefully', async () => {
      // This test assumes the error endpoint is available in non-production
      process.env.NODE_ENV = 'development';
      
      const response = await request(app)
        .get('/api/error')
        .expect(500);

      expect(response.body).toHaveProperty('error');
    });
  });
});