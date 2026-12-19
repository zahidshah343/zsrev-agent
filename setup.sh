#!/usr/bin/env bash
set -e
echo "Setting up zsrev.com Social Campaign & SEO Agent..."
if command -v pkg >/dev/null 2>&1; then
  pkg update -y
  pkg install -y python git
fi
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
if [ ! -f .env ] && [ -f .env.example ]; then
  cp .env.example .env
  echo "Created .env from .env.example — remember to add your API keys!"
fi
echo "Done! Test with: python3 seo_check.py"
