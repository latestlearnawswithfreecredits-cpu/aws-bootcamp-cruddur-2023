#!/usr/bin/env bash

docker build -t backend-flask .
#docker run -p 4567:4567 -e FRONTEND_URL='*' -e BACKEND_URL='*' -d backend-flask