# Usar a imagem base mais recente do Python 3.10
FROM python:3.10.14-slim-bookworm

# Definir o diretório de trabalho
WORKDIR /app

# Instalar e atualizar dependências do sistema
RUN apt-get update && apt-get upgrade -y && apt-get install -y \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    libjpeg-dev \
    zlib1g-dev \
    netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*


# Copiar o arquivo de requisitos
COPY requirements.txt .

# Instalar as dependências do Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar o script de espera (opcional)
COPY wait-for-mysql.sh .
RUN chmod +x wait-for-mysql.sh

# Copiar o restante do código do projeto
COPY . .

# Definir a variável de ambiente para desativar o buffering do Python
ENV PYTHONUNBUFFERED=1

# Expor a porta que o Django usará
EXPOSE 8000

# Comando para rodar o servidor Django com espera para MySQL
CMD ["sh", "-c", "./wait-for-mysql.sh && python manage.py runserver", "0.0.0.0:8000"]