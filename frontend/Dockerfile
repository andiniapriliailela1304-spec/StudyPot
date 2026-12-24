FROM nginx:1.27-alpine

RUN apk add --no-cache gettext
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY . /usr/share/nginx/html
COPY js/config.js.template /opt/studyspot/config.js.template
COPY docker-entrypoint.sh /usr/local/bin/studyspot-entrypoint.sh
RUN chmod +x /usr/local/bin/studyspot-entrypoint.sh

EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/studyspot-entrypoint.sh"]
