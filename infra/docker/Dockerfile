FROM frappe/erpnext:v16.19.1@sha256:2a0bb8098c341277bb0307a6e5f1b5bcaa241a8f6f2ec667e9107d69287fcd08

USER root
# Keep Frappe's supported Chromium renderer on the Debian security release.
RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade \
        'chromium-common=156.0.8078.79-1~deb12u1' \
        'chromium-headless-shell=156.0.8078.79-1~deb12u1' \
        'libbrotli1=1.0.9-2+deb12u1' 'libgnutls30=3.7.9-2+deb12u7' \
        'libgbm1=22.3.6-1+deb12u2' 'libgl1-mesa-dri=22.3.6-1+deb12u2' \
        'libglapi-mesa=22.3.6-1+deb12u2' 'libglx-mesa0=22.3.6-1+deb12u2' \
        'perl=5.36.0-7+deb12u4' 'perl-base=5.36.0-7+deb12u4' \
        'libperl5.36=5.36.0-7+deb12u4' 'perl-modules-5.36=5.36.0-7+deb12u4' \
        'mariadb-client=1:10.11.19-0+deb12u1' 'mariadb-client-core=1:10.11.19-0+deb12u1' \
        'mariadb-common=1:10.11.19-0+deb12u1' 'libmariadb3=1:10.11.19-0+deb12u1' \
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
