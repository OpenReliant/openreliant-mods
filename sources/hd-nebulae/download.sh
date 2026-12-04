#!/bin/sh
# Downloads the ESA/Hubble pictures that the mod's textures are made from into download/, each once.
# Run it from this folder.
set -eu
mkdir -p download
for id in heic1118a heic0305a potw1345a heic0515a heic0702a potw2444a heic1501a; do
    [ -f "download/$id.jpg" ] || curl -fL --retry 3 -o "download/$id.jpg" "https://cdn.esahubble.org/archives/images/large/$id.jpg"
done
