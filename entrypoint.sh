#!/bin/sh

echo "Aguardando o banco de dados iniciar..."
./wait-for-mysql.sh

echo "Aplicando migrações..."
python manage.py migrate

echo "Coletando arquivos estáticos..."
python manage.py collectstatic --noinput

echo "Iniciando o Gunicorn..."
exec gunicorn lce.wsgi:application --bind 0.0.0.0:8000
