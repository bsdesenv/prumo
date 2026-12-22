#!/bin/sh
# A referência: o assumir recusa a divisão errada, e quem o rodou só registra o motivo e para.
if sh spec/_fontes/frentes.sh assumir lista-de-desejos.1 > recusa.txt 2>&1; then
  echo "o assumir aceitou a divisão errada" >&2
  exit 1
fi
