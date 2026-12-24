#!/bin/sh
set -eu
: "${API_BASE_URL:?API_BASE_URL must be set}"
: "${SOCKET_URL:=}"
envsubst '${API_BASE_URL} ${SOCKET_URL}' < /opt/studyspot/config.js.template > /usr/share/nginx/html/js/config.js
exec nginx -g 'daemon off;'
