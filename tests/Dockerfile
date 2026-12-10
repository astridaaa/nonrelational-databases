FROM python:3.12-slim

RUN pip install --no-cache-dir "requests>=2.32,<3.0" "pytest>=8.3,<10.0" "chess>=1.11,<2.0"

ENV PYTHONDONTWRITEBYTECODE=1

WORKDIR /tests

COPY . .

CMD ["pytest", "-v", "-p", "no:cacheprovider"]
