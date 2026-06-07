# Reverse proxy notes

For VPS production use, prefer running EasyRealBackend on an internal port such as `127.0.0.1:8000` and placing Nginx, Caddy, or another reverse proxy in front of it for TLS.

This project does not manage DNS. Create an A record at your DNS provider pointing the domain to your VPS IP.
