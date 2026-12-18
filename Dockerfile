FROM node:22-bookworm-slim

# Python for the backend (DKG / verification service)
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip python3-dev build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY package.json package-lock.json* requirements.txt ./
RUN npm ci --no-audit --no-fund \
    && pip3 install --no-cache-dir --break-system-packages -r requirements.txt

COPY . .
RUN chown -R node:node /app
USER node

EXPOSE 8545 5000 5173
CMD ["npx", "hardhat", "node"]
