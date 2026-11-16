# Phase 1 dependency lock

The Compose file and Dockerfile are the machine-readable image locks. The registry resolved all three source references to OCI digests. The official ERPNext image includes Frappe in the same artifact. The pre-audit Linux/amd64 local image was `sha256:4d122040d77f04e82e48e96185b31ca314a992d667d96fcc5aded93c0f8cc5ea`. The security build produced `sha256:5049bb6b317c2423bfb0d6089ae887f6e43a1b07736a1303faf9bb16f9e89762`.

| Artifact | Selected version or evidence |
| --- | --- |
| Topology reference | Frappe Docker v4.2.0, Git commit `61d35da827ebc04d01b64c9e78385597ccebc9d8` |
| ERPNext/Frappe/Bench | ERPNext 16.19.1, Frappe 16.18.3, Bench 5.29.1, read inside the built backend |
| Python and package tooling | Python 3.14.2, pip 26.1.1, Node 24.12.0 and Yarn 1.22.22, read inside the built backend |
| MariaDB | 11.8.9, confirmed with `SELECT VERSION()` from the site. Digest pinned with upstream v4.2.0 snapshot-isolation workaround. |
| Redis and worker | Redis 8.6.8 from `redis-server --version`, RQ 2.6.1 from worker startup logs |
| Engine and Compose | Linux Engine 29.9.3 with Compose 5.7.0 for runtime; standalone 5.7.1 for initial static validation |
| Custom app | 0.1.0, no declared independent runtime dependencies; inherits ERPNext and Frappe. Build backend pinned to setuptools 82.0.1, verified in the PyPI release API. |
| PDF packages | Chromium common and headless shell pinned to Debian Bookworm Security `156.0.8078.79-1~deb12u1`. APT installed required `liblcms2-2` 2.14-2+deb12u1 and `libopenjp2-7` 2.5.0-2+deb12u3. wkhtmltox remains 1:0.12.6.1-3.bookworm. |

The upstream image shipped Requests 2.34.2 while its Frappe package requires `requests~=2.33.0`. The local Dockerfile pins Requests 2.33.1 and runs `pip check` at build time. Both build-time and runtime checks passed after the pin. The exact Python environment was captured outside the repository at `%LOCALAPPDATA%/AINTRIX/dev/phase1-pip-freeze.txt`. [Requests release history](https://github.com/psf/requests/blob/main/HISTORY.md)

Phase 1 inherits native frontend assets. Vue 3/Frappe UI/Tailwind version selection belongs to the custom frontend phase. HRMS, Insights and AI are outside this stack. See the [security review](../security/phase-1-security-review.md) for scan results. Licensing and distribution review remains open before wider use.

[Frappe Docker v4.2.0](https://github.com/frappe/frappe_docker/tree/v4.2.0) · [Frappe prerequisites](https://docs.frappe.io/framework/user/en/installation) · [Frappe licenses](https://docs.frappe.io/legal/others/license-and-trademark)

## Final triage image

Pre-uv rollback digest `sha256:529ae5b6aac6087554bcca55e26a13170aecced4ed1708d6b55b7df1a695be3e`.

| Component | Final pin |
| --- | --- |
| Debian Brotli and GnuTLS | libbrotli1 1.0.9-2+deb12u1, libgnutls30 3.7.9-2+deb12u7 |
| Mesa | libgbm1, libgl1-mesa-dri, libglapi-mesa and libglx-mesa0 22.3.6-1+deb12u2 |
| Perl | perl, perl-base, libperl5.36 and perl-modules-5.36 5.36.0-7+deb12u4 |
| Debian MariaDB client | mariadb-client, mariadb-client-core, mariadb-common and libmariadb3 1:10.11.19-0+deb12u1 |
| Python | GitPython 3.1.59 and certifi 2026.10.18 in Bench and app environments. Brotli 1.2.1 in the app environment. |

Frappe 16.18.3 declares `Pillow~=12.2.0` and `PyJWT~=2.12.1`. Scanner fixes 13.0.0 and 2.14.0 fall outside those constraints. [Pinned Frappe metadata](https://github.com/frappe/frappe/blob/v16.18.3/pyproject.toml)

## Targeted uv remediation

Current application digest `sha256:e93055ec78e3ac362748f06c4f826690ad544141e5ff3562dec240948ea67306`. The Dockerfile upgrades the separate system Bench environment to Bench 5.31.1, uv 0.13.5, setuptools 83.0.0 and GitPython 3.2.1, with Requests 2.33.1 and certifi 2026.10.18. The application environment retains GitPython 3.1.59 and its existing package pins. The built and live Frappe, ERPNext and AINTRIX application versions are unchanged. [Bench 5.31.1 metadata](https://github.com/frappe/bench/blob/v5.31.1/pyproject.toml)

## Isolated framework trial

The trial starts from the current image digest under a separate local alias and checks out Frappe v16.56.0 at commit `49789a1711d4dde2be9c6888efe35651465f4b64`. ERPNext 16.19.1, Bench 5.31.1 and uv 0.13.5 come from the pinned baseline. Candidate findings and promotion gates are recorded in the [framework upgrade trial](phase-1-framework-upgrade-trial.md).

The [clean runtime trial](phase-1-clean-image-trial.md) records the derived clean image ID, build inputs, framework and runtime inventory, and remaining reproducibility gate.

The [aligned-candidate record](phase-1-aligned-candidate.md) documents the verified Frappe and ERPNext revisions and final build evidence.

The isolated security candidate pins libexpat1 2.5.0-1+deb12u5 and nginx/nginx-common 1.22.1-9+deb12u10. It disables Chromium rendering and retains wkhtmltopdf 0.12.6.1. [Exact image and reproducible build](phase-1-security-candidate.md)
