from usuarios.models import Perfil

#FUNÇÃO QUE RETORNA EM TODAS AS VIEWS A FOTO DO USER
def perfil_global(request):
    perfil = None
    if request.user.is_authenticated:
        try:
            perfil = request.user.perfil
        except Perfil.DoesNotExist:
            perfil = None
    return {'perfil': perfil}