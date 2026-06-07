# Firewall notes

`init.sh` can optionally open the configured API port, but only after showing a sudo confirmation summary.

Supported tools:
- `ufw`: runs `sudo ufw allow <port>/tcp`
- `firewall-cmd`: runs `sudo firewall-cmd --add-port=<port>/tcp --permanent` and reloads firewalld

Reverse proxy deployments usually expose only ports 80/443 publicly and keep the API on 127.0.0.1:8000.
