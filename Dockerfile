# Use Debian-based Python image
FROM python:3.10-slim-bullseye

# Install Node.js, npm, FFmpeg, and Chromium (with all system rendering dependencies)
RUN apt-get update && apt-get install -y \
    curl \
    ffmpeg \
    chromium \
    fonts-liberation \
    libnss3 \
    libxss1 \
    libasound2 \
    libatk-bridge2.0-0 \
    libgtk-3-0 \
    && curl -fsSL https://deb.nodesource.com/setup_18.x | bash - \
    && apt-get install -y nodejs \
    && rm -rf /var/lib/apt/lists/*

# Set up Puppeteer environment to use system Chromium
ENV PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=true
ENV PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium

# Set working directory
WORKDIR /app

# Copy dependency files
COPY requirements.txt package.json ./

# Install Python and Node.js dependencies
RUN pip install --no-cache-dir -r requirements.txt \
    && npm install

# Copy application files
COPY . .

# Expose Streamlit dashboard port
EXPOSE 8501

# Command is specified in docker-compose for each service
CMD ["python", "run.py", "dashboard"]
