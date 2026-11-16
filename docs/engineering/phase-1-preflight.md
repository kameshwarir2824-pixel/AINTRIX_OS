# Phase 1 host preflight

| Probe | Result |
| --- | --- |
| Windows | Windows 11 Home, build 26200, medium-integrity process |
| Processor and RAM | 8 cores / 12 logical processors, about 15.7 GiB visible, about 3.5 GiB free when checked |
| Disk | About 40 GiB free on C: at inspection |
| WSL | Default version 2. Existing JarvisSandbox distro listed as stopped; it was left untouched. CIM reported firmware virtualization disabled. Actual Docker VM boot is untested. |
| Docker | CLI absent from PATH and standard Desktop path; no Docker service found. Standalone Compose could not connect to the default Docker named pipe. Running container inventory is unavailable. |
| Compose | Standalone v5.7.1 Windows x86-64 verified against its official GitHub release asset SHA-256; static parsing works |
| Host tooling | Git 2.54.0.windows.1, Node 24.15.0, Python 3.11.9, Ruff 0.16.6 |
| Ports | No listeners returned for TCP 18080, 3306 or 6379 |
| Git | Existing unborn repository with no remote or tracked files at inspection |
| Workspace | OneDrive-synced Windows path. Filesystem throughput was not benchmarked. Build copies app source; database, queue and site files use Docker-managed Linux volumes to avoid live database files under OneDrive. |

## Resume check

Docker Desktop 4.99.0 is now running with the WSL2 Linux backend. The `desktop-linux` context returned Docker Engine and CLI 29.9.3, Compose 5.7.0, 12 logical processors and about 7.6 GiB VM RAM. The Docker executable was installed but absent from this shell's PATH. Running it by absolute path reached the engine, but builds could not resolve `docker-credential-desktop` until the Desktop bin directory was added to the process PATH.

```powershell
$env:Path = "C:\Program Files\Docker\Docker\resources\bin;$env:Path"
docker version
docker compose version
```
