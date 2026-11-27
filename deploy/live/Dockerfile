# The Junoview live server (a prototype) as one container.
# Build from the repository root:
#
#     docker build -f deploy/live/Dockerfile -t junoview-live .
#     docker run -p 8800:8800 -v junoview-live:/data \
#         -e JUNOVIEW_PUBLIC_URL=https://slides.example.org junoview-live
#
# .github/workflows/live-image.yml publishes it as
# ghcr.io/alexborowiak/junoview-live, which a host such as Railway runs as
# it is (deploy/live/RAILWAY.md). Put HTTPS in front of it (the
# platform's, or Caddy): see LIVE-SERVER.md.
FROM python:3.12-slim
LABEL org.opencontainers.image.title="Junoview live server" \
      org.opencontainers.image.description="Share Junoview presentations live from a server of your own (prototype)" \
      org.opencontainers.image.licenses="Apache-2.0"
WORKDIR /app
COPY pyproject.toml README.md LICENSE NOTICE ./
COPY src ./src
RUN pip install --no-cache-dir . && rm -rf /app/src
# /data holds the rooms, the host key and the signing secret. Keep it on a
# volume, or every restart forgets them and signs everyone out. There is
# no VOLUME line because Railway refuses an image that names one and
# mounts its own volume at /data; `docker run -v` still works.
ENV JUNOVIEW_LIVE_DATA=/data PYTHONUNBUFFERED=1
RUN mkdir -p /data
EXPOSE 8800
CMD ["junoview", "--live-server", "--host", "0.0.0.0", "--trust-proxy"]
