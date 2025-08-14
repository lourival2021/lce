from django.views.generic import TemplateView
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import Especialidade
from django.shortcuts import render,redirect
from django.contrib import messages
from laudos.models import ECG
from usuarios.models import Perfil
from pacientes.models import Paciente
import logging


logger = logging.getLogger(__name__)


class Dashboard(LoginRequiredMixin, TemplateView):
    login_url = '/accounts/login/'
    template_name = 'dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        paciente = None
        exames = ECG.objects.none()
        perfil = None
        pacientes = []

        try:
            if not self.request.user.is_superuser:
                perfil = Perfil.objects.get(usuario=self.request.user)
                pacientes = Paciente.objects.filter(perfil=perfil, id__isnull=False).select_related('perfil__usuario', 'endereco')
                paciente = pacientes.first()
                if paciente:
                    if hasattr(ECG, 'usuario'):
                        exames = ECG.objects.filter(usuario=self.request.user, paciente=paciente).select_related('paciente__perfil__usuario')
                    else:
                        exames = ECG.objects.filter(paciente__perfil__usuario=self.request.user, paciente=paciente).select_related('paciente__perfil__usuario')
                    logger.debug(f"Primeiro paciente carregado: {paciente}, Exames: {exames.count()}")
            else:
                pacientes = Paciente.objects.filter(id__isnull=False).select_related('perfil__usuario', 'endereco')
                paciente = pacientes.first()
                if paciente:
                    exames = ECG.objects.filter(paciente=paciente).select_related('paciente__perfil__usuario')
                    logger.debug(f"Primeiro paciente (superusuário): {paciente}, Exames: {exames.count()}")

            if not paciente:
                messages.warning(self.request, "Nenhum paciente encontrado.")
                context['no_paciente'] = True
                logger.info("Nenhum paciente encontrado para o usuário.")

        except Perfil.DoesNotExist:
            if not self.request.user.is_superuser:
                messages.error(self.request, "Usuário não está associado a um perfil.")
                context['no_perfil'] = True
                logger.error(f"Perfil não encontrado para usuário {self.request.user.id}")
        except Exception as e:
            logger.error(f"Erro ao carregar contexto do dashboard para usuário {self.request.user.id}: {e}")
            messages.error(self.request, "Erro ao carregar o dashboard. Tente novamente.")

        context.update({
            'paciente': paciente,
            'exames': exames,
            'perfil': perfil,
            'pacientes': pacientes,
        })
        return context

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        if context.get('no_paciente') or context.get('no_perfil'):  # Corrigido 'no_empresa'
            # Redirecionar para a criação de pacientes
            return redirect('paciente_create')  # Ajuste para o nome correto da URL
        return super().get(request, *args, **kwargs)
    
######################################################################

@login_required
def especialidade_list(request):
    especialidades = Especialidade.objects.all()
    return render(request, 'core/especialidade_list.html', {'especialidades': especialidades})

#########################################################################
