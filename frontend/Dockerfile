FROM node:24-alpine AS build
WORKDIR /app
COPY package*.json ./
# ponytail: npm install, not ci — the wasm32-wasi optional deps make ci's
# lockfile sync check fail across npm versions; install resolves fine.
RUN npm install --no-audit --no-fund
COPY . .
RUN npm run build

# Production: nginx serves static files and proxies /api to the backend
FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
