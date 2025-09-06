# SSB Coach 1A Frontend - Production Dockerfile
# Multi-stage build for optimal production deployment

# Stage 1: Base Node.js image
FROM node:18-alpine AS base

# Install system dependencies
RUN apk add --no-cache \
    dumb-init \
    curl \
    tzdata \
    && ln -sf /usr/share/zoneinfo/Asia/Kolkata /etc/localtime \
    && echo "Asia/Kolkata" > /etc/timezone

# Create app directory
WORKDIR /app

# Create non-root user for security
RUN addgroup -g 1001 -S nodejs && \
    adduser -S ssbcoach1a -u 1001 -G nodejs

# Stage 2: Dependencies installation
FROM base AS deps

# Copy package files
COPY package*.json ./
COPY yarn.lock* ./

# Install dependencies
RUN npm ci --only=production --no-audit --no-fund && \
    npm cache clean --force

# Stage 3: Development dependencies (for building)
FROM base AS build-deps

# Copy package files
COPY package*.json ./
COPY yarn.lock* ./

# Install all dependencies including dev dependencies
RUN npm ci --no-audit --no-fund

# Copy source code
COPY . .

# Build assets (if you have a build process)
RUN npm run build || echo "No build script found, skipping..."

# Stage 4: Production image
FROM base AS production

# Set production environment
ENV NODE_ENV=production
ENV PORT=3000

# Create necessary directories
RUN mkdir -p /app/logs /app/public/uploads /app/tmp && \
    chown -R ssbcoach1a:nodejs /app

# Copy production dependencies from deps stage
COPY --from=deps --chown=ssbcoach1a:nodejs /app/node_modules ./node_modules

# Copy built application from build-deps stage
COPY --from=build-deps --chown=ssbcoach1a:nodejs /app .

# Remove development files
RUN rm -rf \
    /app/Dockerfile* \
    /app/.dockerignore \
    /app/.git* \
    /app/README.md \
    /app/docs \
    /app/test* \
    /app/spec \
    /app/*.test.js \
    /app/*.spec.js

# Set file permissions
RUN chmod +x /app/entrypoint.sh || echo "No entrypoint.sh found"

# Switch to non-root user
USER ssbcoach1a

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:3000/health || exit 1

# Expose port
EXPOSE 3000

# Start application with dumb-init
ENTRYPOINT ["dumb-init", "--"]
CMD ["node", "app.js"]