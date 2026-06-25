FROM python:3.11-slim

ENV LC_ALL=C.UTF-8
ENV LANG=C.UTF-8

RUN apt-get update && apt-get install -y \
    libxrender1 \
    libxext6 \
    libexpat1 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    flask \
    mysql-connector-python \
    rdkit \
    Pillow

ADD app.py /srv/app.py
ADD templates /srv/templates
ADD static /srv/static

WORKDIR /srv

ENV FLASK_APP=/srv/app.py

CMD ["flask", "run", "--host=0.0.0.0", "--port=5000"]