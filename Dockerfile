FROM node:22-bullseye

# Install Python and build dependencies
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy dependency files
COPY package.json package-lock.json* requirements.txt ./

# Install npm and pip packages
RUN npm install
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy the rest of the project
COPY . .

# Expose ports: 8545 (hardhat), 5000 (dkg server), 5173 (Vite dev server)
EXPOSE 8545 5000 5173

# Run local Hardhat node by default (can be overridden by services)
CMD ["npx", "hardhat", "node"]
