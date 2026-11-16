# Start, stop and rebuild

Run from the repository root. Stop preserves the development site, database and queue volumes.

```sh
docker compose -f infra/docker/compose.yaml up -d
docker compose -f infra/docker/compose.yaml stop
docker compose -f infra/docker/compose.yaml restart
docker compose -f infra/docker/compose.yaml build configurator
docker compose -f infra/docker/compose.yaml up -d --force-recreate
docker compose -f infra/docker/compose.yaml ps -a
```

After an app update, back up the site before running the migration command in [local setup](local-setup.md). After restart, rerun the file verification and queue smoke checks. Compare the site app list and files against the pre-restart state. Rebuilds reuse named volumes. Volume deletion removes persistent development data.
