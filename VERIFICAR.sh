#!/bin/sh
# Verificacao independente com GNU binutils; nao instala nem executa DOSBox.
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
python3 tools/nasm_para_gas.py . "$tmp/core.s"
as --32 -o "$tmp/core.o" "$tmp/core.s"
ld -m elf_i386 -T tools/dos16.ld -o "$tmp/core.elf" "$tmp/core.o"
objcopy -O binary "$tmp/core.elf" "$tmp/CORE.COM"
if cmp -s CORE.COM "$tmp/CORE.COM"; then
  echo 'Binario distribuido identico ao reconstruido com GNU binutils.'
else
  echo 'Binario diferente do produzido pelo montador GNU; se recompilado com NASM, confira a diferenca antes de concluir que e um erro.'
fi
python3 tools/testes_regressao.py "$tmp/core.elf" "$tmp/CORE.COM"
