#!/usr/bin/env bash
# 桌面软件。调试网页: python3 server.py --http
cd "$(dirname "$0")"
exec python3 desktop_app.py "$@"
