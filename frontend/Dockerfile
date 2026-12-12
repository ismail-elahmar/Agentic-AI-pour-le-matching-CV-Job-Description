
# ==========================================
# 1. Etape Build React
# ==========================================
FROM node:22-alpine AS build

WORKDIR /app

# Copier les dépendances
COPY package*.json ./

# Installer les dépendances
RUN npm install

# Copier le code React
COPY . .

# Construire React
RUN npm run build

# ==========================================
# 2. Serveur de production Nginx
# ==========================================
FROM nginx:alpine

# Supprimer la configuration par défaut
RUN rm /etc/nginx/conf.d/default.conf

# Copier les fichiers React compilés
COPY --from=build /app/dist /usr/share/nginx/html

# Copier notre configuration Nginx
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
