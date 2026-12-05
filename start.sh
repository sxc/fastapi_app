#!/bin/sh
set -e
cd "$(dirname "$0")"
docker build -t fastapi-products .
docker run --rm -p 8000:8000 fastapi-products
