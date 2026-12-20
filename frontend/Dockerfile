# 1. korak: Node pravi statičke fajlove (HTML, JS, CSS) u folderu dist/
FROM node:24-alpine AS build
WORKDIR /app

# Prvo samo spisak paketa: dok se on ne promeni, Docker koristi keš i ne instalira ponovo
COPY package.json package-lock.json ./
RUN npm ci

COPY . .
# Adresa Engine-a se "upeče" u JS pri build-u. Browser radi na tvom računaru,
# pa je to localhost:5000, a ne ime servisa "engine".
ARG VITE_API_URL=http://localhost:5000/api
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

# 2. korak: u konačni image ide samo nginx i dist/, bez Node-a i node_modules
FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
