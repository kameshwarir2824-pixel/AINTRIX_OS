FROM frappe/erpnext:v16.19.1@sha256:2a0bb8098c341277bb0307a6e5f1b5bcaa241a8f6f2ec667e9107d69287fcd08

USER root
# Keep Frappe's supported Chromium renderer and its dependencies on the latest
# Debian security release. Exact version pins were removed because Debian drops
# superseded security builds from its mirrors, which makes pinned builds fail
# (apt-get exit code 100). --only-upgrade never installs new packages.
RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade \
        chromium-common chromium-headless-shell \
        libbrotli1 libgnutls30 \
        libgbm1 libgl1-mesa-dri libglapi-mesa libglx-mesa0 \
        perl perl-base libperl5.36 perl-modules-5.36 \
        mariadb-client mariadb-client-core mariadb-common libmariadb3 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*
# Bench 5.31.1 supports the patched uv line in its separate Python environment.
RUN python -m pip install --no-deps \
        'frappe-bench==5.31.1' 'uv==0.13.5' 'setuptools==83.0.0' \
        'GitPython==3.2.1' 'certifi==2026.10.18' 'requests==2.33.1' \
    && python -m pip check
USER frappe

WORKDIR /home/frappe/frappe-bench
COPY --chown=frappe:frappe apps/aintrix_os apps/aintrix_os
# The bundled Frappe 16.18.3 metadata requires requests~=2.33.0.
RUN env/bin/python -m pip install --no-deps \
        'requests==2.33.1' 'GitPython==3.1.59' 'certifi==2026.10.18' 'Brotli==1.2.1' \
        -e apps/aintrix_os \
    && env/bin/python -m pip check
