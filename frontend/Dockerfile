FROM nginx:alpine

# Serve the static chat page and proxy /api to the backend
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html styles.css app.js /usr/share/nginx/html/

EXPOSE 80
