# SPDX-FileCopyrightText: (c) 2018-2026 Siemens
# SPDX-License-Identifier: MIT

FROM python:3.14-slim
LABEL maintainer="thomas.graf@siemens.com"

ARG MY_PATH=/opt/capycli

# install dependencies
RUN apt-get update && \
    apt-get install -y \
    curl \
    zip \
    git \
    && apt-get clean
RUN rm -rf /var/cache/apt/archives /var/lib/apt/lists

# Install CaPyCLI wheel
COPY dist/capycli-*-py3-none-any.whl .
RUN pip install --root-user-action=ignore *.whl

ENV FORCE_COLOR=1

# reset entrypoint
ENTRYPOINT []
