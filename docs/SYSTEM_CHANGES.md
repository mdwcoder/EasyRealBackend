# System Changes

EasyRealBackend does not silently modify the system and does not silently use sudo.

`init.sh` may perform system-level changes only when explicitly selected and confirmed.

Possible systemd changes:

- Create `/etc/systemd/system/<service-name>.service`
- Run `sudo systemctl daemon-reload`
- Optionally run `sudo systemctl enable <service-name>`

Possible firewall changes:

- With UFW: `sudo ufw allow <port>/tcp`
- With firewalld: `sudo firewall-cmd --add-port=<port>/tcp --permanent` and `sudo firewall-cmd --reload`

Possible PostgreSQL changes when explicitly selected:

- Run `sudo -u postgres psql` to create or update the application role
- Run `sudo -u postgres createdb` to create the application database
- Grant privileges on the configured database to the configured application role

Permissions:

- The service runs as the Linux user selected during init.
- The project directory must be readable by that user.
- The SQLite database path must be writable by that user.

Never changed automatically:

- DNS records
- TLS certificates
- Reverse proxy configuration
- Root user configuration
- Existing unrelated services
- PostgreSQL roles/databases unless the PostgreSQL setup option is selected and confirmed

Undo service creation:

```bash
sudo systemctl disable <service-name>
sudo systemctl stop <service-name>
sudo rm /etc/systemd/system/<service-name>.service
sudo systemctl daemon-reload
```

Undo PostgreSQL setup:

```bash
sudo -u postgres dropdb <database-name>
sudo -u postgres dropuser <application-user>
```
