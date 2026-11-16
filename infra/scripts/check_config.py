"""Validate the resolved Compose model supplied as JSON on standard input."""

import json
import sys

config = json.load(sys.stdin)
services = config["services"]
expected = {
    "configurator",
    "backend",
    "frontend",
    "websocket",
    "queue-short",
    "queue-long",
    "scheduler",
    "db",
    "redis-cache",
    "redis-queue",
}
if set(services) != expected:
    raise SystemExit("Unexpected service inventory")
for name in expected - {"db", "redis-cache", "redis-queue"}:
    if not any(
        option in ("no-new-privileges:true", "no-new-privileges=true")
        for option in services[name].get("security_opt", [])
    ):
        raise SystemExit(f"Missing no-new-privileges on {name}")
if services["queue-short"].get("command") != [
    "bench",
    "worker",
    "--queue",
    "short,default",
]:
    raise SystemExit("Short worker must receive both queues as one argument")
for name, service in services.items():
    if service.get("network_mode") == "host" or service.get("privileged"):
        raise SystemExit(f"Unsafe Docker options for {name}")
    ports = service.get("ports", [])
    if name == "frontend":
        if len(ports) != 1 or ports[0].get("host_ip") != "127.0.0.1":
            raise SystemExit("Frontend must publish exactly one loopback port")
    elif ports:
        raise SystemExit(f"Unexpected host port on {name}")
print("PASS: service inventory and loopback-only host publication")
