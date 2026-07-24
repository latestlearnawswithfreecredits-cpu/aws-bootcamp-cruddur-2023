#!/usr/bin/env bash

docker build -t frontend-react-js .
docker run -p 3000:3000 -d frontend-react-js