FROM python:3.12-slim-bookworm

RUN pip install --no-cache-dir --upgrade pip setuptools wheel

COPY requirements.docker.txt /build/requirements.docker.txt

RUN pip install --no-cache-dir -r /build/requirements.docker.txt

COPY pyproject.toml README.md /build/

COPY src /build/src

WORKDIR /build

RUN pip install --no-cache-dir -e .

RUN python -m spacy download en_core_web_sm

ENTRYPOINT ["movie_keywords"]
