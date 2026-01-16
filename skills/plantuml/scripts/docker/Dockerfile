FROM plantuml/plantuml:latest

RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    fonts-noto-cjk \
    fonts-noto-color-emoji \
  && rm -rf /var/lib/apt/lists/* \
  && fc-cache -f

