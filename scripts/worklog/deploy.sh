#!/bin/bash
#
# deploy.sh - Deploy Worklog.app to /Applications
#

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
APP_NAME="Worklog.app"
SOURCE_APP="$SCRIPT_DIR/dist/$APP_NAME"
DEST_APP="/Applications/$APP_NAME"

echo "=== Worklog Deploy Script ==="
echo ""

# Check if built app exists
if [ ! -d "$SOURCE_APP" ]; then
    echo "Error: $SOURCE_APP not found."
    echo "Run 'make build' first."
    exit 1
fi

# Stop running app if any
echo "Stopping any running Worklog instances..."
pkill -f "Worklog" 2>/dev/null || true
sleep 1

# Remove old installation
if [ -d "$DEST_APP" ]; then
    echo "Removing old installation..."
    rm -rf "$DEST_APP"
fi

# Copy new app
echo "Installing to /Applications..."
cp -R "$SOURCE_APP" "$DEST_APP"

# Set permissions
chmod -R 755 "$DEST_APP"

echo ""
echo "=== Deploy Complete ==="
echo "Installed: $DEST_APP"
echo ""
echo "To start the app:"
echo "  open /Applications/Worklog.app"
echo ""
echo "To add to Login Items:"
echo "  System Settings > General > Login Items > Add Worklog"
