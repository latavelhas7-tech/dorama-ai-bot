FROM node:20-slim

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build
RUN npm prune --omit=dev

RUN mkdir -p /app/data

EXPOSE 3000

CMD ["node", "--enable-source-maps", "dist/index.mjs"]
