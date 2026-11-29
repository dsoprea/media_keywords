FROM python:3.12-slim-bookworm

RUN pip install --no-cache-dir --upgrade pip setuptools wheel

COPY requirements.docker.txt /build/requirements.docker.txt

RUN pip install --no-cache-dir -r /build/requirements.docker.txt

COPY pyproject.toml README.md asset/ /build/

COPY src /build/src

WORKDIR /build

RUN pip install --no-cache-dir -e ".[profanity]"

ENTRYPOINT ["media_keywords"]