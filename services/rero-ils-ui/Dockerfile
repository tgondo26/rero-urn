FROM node:18-alpine AS builder

WORKDIR /app

# Clone RERO-ILS-UI
RUN apk add --no-cache git && \
    git clone --depth=1 https://github.com/rero/rero-ils-ui.git /app/rero-ils-ui

WORKDIR /app/rero-ils-ui

ARG API_BASE_URL=http://localhost:5000
ENV API_BASE_URL=$API_BASE_URL

RUN npm ci --legacy-peer-deps
RUN npm run build -- --configuration production

# --- Nginx stage ---
FROM nginx:1.25-alpine

COPY --from=builder /app/rero-ils-ui/dist/ /usr/share/nginx/html/

COPY nginx-ui.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
