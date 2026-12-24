FROM mcr.microsoft.com/devcontainers/python:3.14

# scripts/setup calls `hass`, which pip installs here for the vscode user.
ENV PATH="/home/vscode/.local/bin:${PATH}"

# `hass` only runs in a virtualenv or a container, which it detects by this file.
# Docker creates it at runtime, but not during the build.
RUN touch /.dockerenv

USER vscode

# Only the files scripts/setup needs; the repository is mounted at runtime.
COPY --chown=vscode:vscode requirements*.txt /tmp/pyloxone/
COPY --chown=vscode:vscode scripts/setup /tmp/pyloxone/scripts/
COPY --chown=vscode:vscode config/configuration.yaml /tmp/pyloxone/config/

RUN /tmp/pyloxone/scripts/setup
