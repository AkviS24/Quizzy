FROM alpine:3.22 AS frontend-source

ARG FRONTEND_COMMIT=ae8e8637e39d328e3b8a55670db77f121deffb49
RUN apk add --no-cache ca-certificates git python3
COPY deployment/patch-quizly-csrf.py /tmp/patch-quizly-csrf.py
RUN git clone --filter=blob:none https://github.com/Developer-Akademie-Backendkurs/project.Quizly.git /src \
    && git -C /src checkout "${FRONTEND_COMMIT}" \
    && test "$(git -C /src rev-parse HEAD)" = "${FRONTEND_COMMIT}" \
    && sed -i 's#http://127.0.0.1:8000/api/#/quizzy-api/#' /src/shared/js/config.js \
    && python3 /tmp/patch-quizly-csrf.py /src/shared/js/auth.js \
    && find /src -type f \( -name '*.html' -o -name '*.css' -o -name '*.js' \) \
       -exec sed -i 's#"/assets/#"/quizzy/assets/#g; s#'\''/assets/#'\''/quizzy/assets/#g; s#url(/assets/#url(/quizzy/assets/#g; s#url("/assets/#url("/quizzy/assets/#g; s#"/pages/#"/quizzy/pages/#g; s#'\''/pages/#'\''/quizzy/pages/#g; s#`/pages/#`/quizzy/pages/#g' {} + \
    && grep -q '/quizzy/pages/' /src/shared/js/auth.js \
    && grep -q '/quizzy/assets/' /src/shared/js/auth.js \
    && grep -q 'X-CSRFToken' /src/shared/js/auth.js \
    && rm -rf /src/.git /tmp/patch-quizly-csrf.py

FROM nginx:1.28-alpine
COPY deployment/quizzy-nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=frontend-source /src/ /usr/share/nginx/html/
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=6 \
  CMD wget -q -O /dev/null http://127.0.0.1:8080/healthz || exit 1
