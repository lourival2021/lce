# views.py
from django.views.generic import TemplateView
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from pacientes.models import Paciente  # ajuste se estiver em outro app
from profissionais.models import Medico
from laudos.models import ECG

class Dashboard(LoginRequiredMixin, TemplateView):
    login_url = '/accounts/login/'
    template_name = 'dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_pacientes'] = Paciente.objects.filter(usuario=self.request.user).count()
        context['total_medicos'] = Medico.objects.filter(usuario=self.request.user).count()
        context['total_ecg'] = ECG.objects.filter(usuario=self.request.user).count()
        return context





      