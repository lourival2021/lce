#!/bin/sh
until nc -z db 3306; do
  echo "Aguardando o MySQL estar pronto..."
  sleep 2
done
