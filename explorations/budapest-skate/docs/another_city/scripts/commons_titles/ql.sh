#!/bin/bash
# ql.sh <query file> <out file> [format]   one question to the public SPARQL service of QLever over the data of Wikimedia Commons
curl -s -m 110 -A "budapest-game-data/1.0" -H "Accept: ${3:-text/tab-separated-values}" --data-urlencode "query@$1" https://qlever.dev/api/wikimedia-commons -o "$2" -w "%{http_code} %{time_total}s %{size_download} bytes\n"
