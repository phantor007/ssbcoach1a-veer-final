/**
 * SSB Coach 1A Frontend - Production Express App with Error Handling
 * Complete production-ready Express server with all critical fixes
 */

const express = require('express');
const path = require('path');
const cors = require('cors');
const helmet = require('helmet');
const compression = require('compression');
const morgan = require('morgan');
const rateLimit = require('express-rate-limit');
const session = require('express-session');
const MongoStore = require('connect-mongo');
const cookieParser = require('cookie-parser');
const flash = require('connect-flash');
const methodOverride = require('method-override');

require('dotenv').config();

const app = express();
const PORT = process.env.PORT || 3000;

// Create logs directory if it doesn't exist
const fs = require('fs');
if (!fs.existsSync('logs')) {
  fs.mkdirSync('logs');
}

// Trust proxy for rate limiting behind reverse proxy
app.set('trust proxy', 1);

// Global error tracking
let errorCount = 0;
const startTime = Date.now();

// CRITICAL: Global uncaught exception handler
process.on('uncaughtException', (err) => {
  console.error('UNCAUGHT EXCEPTION! 💥 Shutting down...', err);
  console.error('Error name:', err.name);
  console.error('Error message:', err.message);
  console.error('Stack trace:', err.stack);
  
  // Log to file
  fs.appendFileSync('./logs/crash.log', `${new Date().toISOString()} - UNCAUGHT EXCEPTION: ${err.stack}\n`);
  
  // Graceful shutdown
  process.exit(1);
});

// CRITICAL: Global unhandled promise rejection handler
process.on('unhandledRejection', (reason, promise) => {
  console.error('UNHANDLED REJECTION! 💥 Shutting down...', reason);
  console.error('Promise:', promise);
  
  // Log to file
  fs.appendFileSync('./logs/crash.log', `${new Date().toISOString()} - UNHANDLED REJECTION: ${reason}\n`);
  
  // Close server gracefully
  server.close(() => {
    console.log('💥 Process terminated!');
    process.exit(1);
  });
});

// CRITICAL: Graceful shutdown handlers
process.on('SIGTERM', gracefulShutdown);
process.on('SIGINT', gracefulShutdown);

function gracefulShutdown(signal) {
  console.log(`Received ${signal}. Shutting down gracefully...`);
  
  server.close(() => {
    console.log('HTTP server closed.');
    
    // Close database connections
    if (mongoose && mongoose.connection) {
      mongoose.connection.close(false, () => {
        console.log('MongoDB connection closed.');
        process.exit(0);
      });
    } else {
      process.exit(0);
    }
  });
  
  // Force close after 10 seconds
  setTimeout(() => {
    console.error('Could not close connections in time, forcefully shutting down');
    process.exit(1);
  }, 10000);
}

// Security middleware
app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      styleSrc: ["'self'", "'unsafe-inline'", "https://cdn.jsdelivr.net", "https://cdnjs.cloudflare.com"],
      scriptSrc: ["'self'", "'unsafe-inline'", "https://cdn.jsdelivr.net", "https://cdnjs.cloudflare.com"],
      imgSrc: ["'self'", "data:", "https:", "blob:"],
      fontSrc: ["'self'", "https://cdnjs.cloudflare.com"],
      connectSrc: ["'self'", process.env.API_BASE_URL || "http://localhost:8000"]
    }
  }
}));

// CORS configuration
const corsOptions = {
  origin: function (origin, callback) {
    const allowedOrigins = [
      'http://localhost:3000',
      'http://localhost:8000',
      'https://ssbcoach1a.com',
      'https://www.ssbcoach1a.com'
    ];
    
    // Allow requests with no origin (like mobile apps or curl requests)
    if (!origin) return callback(null, true);
    
    if (allowedOrigins.includes(origin)) {
      callback(null, true);
    } else {
      callback(new Error('Not allowed by CORS'));
    }
  },
  credentials: true,
  optionsSuccessStatus: 200
};

app.use(cors(corsOptions));

// Compression for better performance
app.use(compression());

// Rate limiting
const limiter = rateLimit({
  windowMs: parseInt(process.env.RATE_LIMIT_WINDOW || 15) * 60 * 1000, // 15 minutes default
  max: parseInt(process.env.RATE_LIMIT_MAX || 100), // limit each IP to 100 requests per windowMs
  message: {
    error: 'Too many requests from this IP, please try again later.',
    retryAfter: parseInt(process.env.RATE_LIMIT_WINDOW || 15) * 60
  },
  standardHeaders: true,
  legacyHeaders: false,
  skip: (req, res) => {
    // Skip rate limiting for health checks
    return req.path === '/health' || req.path === '/ping';
  }
});

app.use(limiter);

// Logging
if (process.env.NODE_ENV === 'production') {
  // Log to file in production
  const accessLogStream = fs.createWriteStream(
    path.join(__dirname, 'logs', 'access.log'),
    { flags: 'a' }
  );
  app.use(morgan('combined', { stream: accessLogStream }));
} else {
  app.use(morgan('dev'));
}

// Body parsing middleware
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true, limit: '10mb' }));
app.use(cookieParser());
app.use(methodOverride('_method'));

// Session configuration with MongoDB store
const sessionConfig = {
  secret: process.env.SESSION_SECRET || 'change-this-in-production',
  resave: false,
  saveUninitialized: false,
  name: 'ssbcoach1a.sid',
  cookie: {
    secure: process.env.NODE_ENV === 'production', // HTTPS only in production
    httpOnly: true,
    maxAge: 24 * 60 * 60 * 1000, // 24 hours
    sameSite: process.env.NODE_ENV === 'production' ? 'strict' : 'lax'
  }
};

// Use MongoDB for session store in production
if (process.env.MONGODB_URI) {
  sessionConfig.store = MongoStore.create({
    mongoUrl: process.env.MONGODB_URI,
    touchAfter: 24 * 3600, // lazy session update
    crypto: {
      secret: process.env.SESSION_SECRET || 'change-this-in-production'
    }
  });
}

app.use(session(sessionConfig));
app.use(flash());

// View engine setup
app.set('views', path.join(__dirname, 'views'));
app.set('view engine', 'ejs');

// CRITICAL: Static files configuration
app.use(express.static(path.join(__dirname, 'public'), {
  maxAge: process.env.NODE_ENV === 'production' ? '1d' : '0',
  etag: true,
  lastModified: true
}));

// Global middleware for locals
app.use((req, res, next) => {
  res.locals.user = req.session.user || null;
  res.locals.isAuthenticated = !!req.session.user;
  res.locals.messages = req.flash();
  res.locals.currentPath = req.path;
  res.locals.NODE_ENV = process.env.NODE_ENV;
  next();
});

// Health check endpoint
app.get('/health', (req, res) => {
  const uptime = Date.now() - startTime;
  const memUsage = process.memoryUsage();
  
  res.json({
    status: 'healthy',
    timestamp: new Date().toISOString(),
    uptime: uptime,
    environment: process.env.NODE_ENV,
    memory: {
      rss: Math.round(memUsage.rss / 1024 / 1024) + ' MB',
      heapTotal: Math.round(memUsage.heapTotal / 1024 / 1024) + ' MB',
      heapUsed: Math.round(memUsage.heapUsed / 1024 / 1024) + ' MB',
      external: Math.round(memUsage.external / 1024 / 1024) + ' MB'
    },
    errors: errorCount
  });
});

// Ping endpoint for load balancer
app.get('/ping', (req, res) => {
  res.status(200).send('pong');
});

// Routes
app.use('/', require('./routes/index'));
app.use('/auth', require('./routes/auth'));

// Dashboard routes (check if file exists)
try {
  app.use('/dashboard', require('./routes/dashboard'));
} catch (error) {
  console.warn('Dashboard routes not found, skipping...');
}

// CRITICAL: 404 handler
app.use('*', (req, res) => {
  res.status(404).render('errors/404', {
    title: 'Page Not Found',
    url: req.originalUrl
  });
});

// CRITICAL: Global error handler
app.use((err, req, res, next) => {
  errorCount++;
  
  // Log error
  console.error('Error occurred:', {
    message: err.message,
    stack: err.stack,
    url: req.url,
    method: req.method,
    ip: req.ip,
    userAgent: req.get('User-Agent'),
    timestamp: new Date().toISOString()
  });

  // Log to file
  const errorLog = {
    timestamp: new Date().toISOString(),
    message: err.message,
    stack: err.stack,
    url: req.url,
    method: req.method,
    ip: req.ip,
    userAgent: req.get('User-Agent')
  };
  
  fs.appendFileSync('./logs/error.log', JSON.stringify(errorLog) + '\n');

  // Send appropriate response
  const isDevelopment = process.env.NODE_ENV === 'development';
  const statusCode = err.statusCode || err.status || 500;
  
  if (req.xhr || req.headers.accept.indexOf('json') > -1) {
    // API request - send JSON response
    res.status(statusCode).json({
      success: false,
      message: isDevelopment ? err.message : 'Internal server error',
      error: isDevelopment ? err : {}
    });
  } else {
    // Web request - render error page
    res.status(statusCode).render('errors/500', {
      title: 'Server Error',
      message: isDevelopment ? err.message : 'Something went wrong',
      error: isDevelopment ? err : {}
    });
  }
});

// Start server
const server = app.listen(PORT, '0.0.0.0', () => {
  console.log(`🚀 SSB Coach 1A Frontend running on port ${PORT}`);
  console.log(`📝 Environment: ${process.env.NODE_ENV}`);
  console.log(`🔗 API URL: ${process.env.API_BASE_URL || 'http://localhost:8000'}`);
  
  // PM2 ready signal
  if (process.send) {
    process.send('ready');
  }
});

// Handle server errors
server.on('error', (error) => {
  if (error.syscall !== 'listen') {
    throw error;
  }

  const bind = typeof PORT === 'string' ? 'Pipe ' + PORT : 'Port ' + PORT;

  switch (error.code) {
    case 'EACCES':
      console.error(bind + ' requires elevated privileges');
      process.exit(1);
      break;
    case 'EADDRINUSE':
      console.error(bind + ' is already in use');
      process.exit(1);
      break;
    default:
      throw error;
  }
});

// Keep process alive and monitor memory
setInterval(() => {
  const memUsage = process.memoryUsage();
  const memUsedMB = Math.round(memUsage.heapUsed / 1024 / 1024);
  
  // Log memory usage every 5 minutes
  if (memUsedMB > 800) { // Alert if using more than 800MB
    console.warn(`High memory usage: ${memUsedMB}MB`);
  }
  
  // Force garbage collection if available
  if (global.gc && memUsedMB > 500) {
    global.gc();
  }
}, 5 * 60 * 1000); // Every 5 minutes

module.exports = app;