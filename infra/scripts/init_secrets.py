"""Generate the development database root password outside Git."""

import os
import secrets
from pathlib import Path


def main():
    default_file = (
        Path(__file__).resolve().parents[1] / "docker" / "secrets" / "db-root"
    )
    secret_file = Path(os.environ.get("AINTRIX_DB_SECRET_FILE", default_file))
    if not secret_file.is_absolute():
        raise SystemExit("AINTRIX_DB_SECRET_FILE must be an absolute path.")
    folder = secret_file.parent
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        descriptor = os.open(secret_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print("Existing database secret retained.")
        return
    with os.fdopen(descriptor, "w", encoding="ascii") as stream:
        stream.write(secrets.token_urlsafe(32))
    print("Local database secret created.")


if __name__ == "__main__":
    main()
