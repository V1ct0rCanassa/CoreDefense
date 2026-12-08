#!/bin/sh
# Compilacao oficial do projeto em NASM. Preserva o binario em caso de erro.
set -eu
cd "$(dirname "$0")"
command -v nasm >/dev/null || { echo 'Instale o NASM: sudo apt install nasm'; exit 1; }
tmp=$(mktemp ./CORE.XXXXXX)
trap 'rm -f "$tmp"' EXIT HUP INT TERM
nasm -f bin main.asm -o "$tmp"
test -s "$tmp"
mv "$tmp" CORE.COM
printf 'CORE.COM compilado: '; wc -c < CORE.COM
