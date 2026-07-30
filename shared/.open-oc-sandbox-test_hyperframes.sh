#!/bin/bash
set -e
CONTAINER_NAME="oc-sandbox-test_hyperframes"
SERVE_PATH="shared/.open-video-oc-sandbox-test_hyperframes.html"
PORT="3000"
HOST_PORT=$(docker port "$CONTAINER_NAME" "$PORT" 2>/dev/null | head -1 | cut -d: -f2)
if [ -z "$HOST_PORT" ]; then
    echo "Error: Container $CONTAINER_NAME not running."
    exit 1
fi
echo "Opening http://localhost:$HOST_PORT/$SERVE_PATH"
explorer.exe "http://localhost:$HOST_PORT/$SERVE_PATH"
