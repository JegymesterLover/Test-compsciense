#!/usr/bin/env bash

while true; do
    number=$((RANDOM % 100 + 1))

    if mosquitto_pub -h 10.152.33.188 -p 1883 \
        -t 'test/aleks/random' -m "$number" -q 1; then
        printf '%s Published %s\n' "$(date -Is)" "$number"
    fi

    sleep 120
done
