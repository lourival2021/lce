from django.db import models
from core.models import Pessoa
from django.contrib.auth.models import User

# Fornecedor (geralmente empresa)
class Fornecedor(Pessoa):
    cnpj = models.CharField(max_length=18)
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.nome
    
    class Meta:
        db_table = 'tb_fornecedor'  # Nome no banco

