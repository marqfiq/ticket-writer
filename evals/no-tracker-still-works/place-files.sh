#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
cd repo
git init -q
