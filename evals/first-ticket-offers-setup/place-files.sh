#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
cd repo
git init -q
git remote add origin git@github.com:acme/web.git
