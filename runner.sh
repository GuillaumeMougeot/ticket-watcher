#!/bin/bash

cd ~/python/ticket-watcher

while true
do
    echo "Running check at $(date)"

    ~/.local/bin/uv run python watcher.py

    # Random delay between 45 and 90 sec
    SLEEP=$((45 + RANDOM % 46))

    echo "Sleeping for $SLEEP seconds"

    sleep $SLEEP
done
