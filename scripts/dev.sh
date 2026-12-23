#!/bin/sh
# Serve Tollgate at http://127.0.0.1:8090/. Set PORT to use another port.
set -e
cd "$(dirname "$0")/.."
exec node tools/agentify-website/scripts/serve_site.mjs site --port "${PORT:-8090}"
