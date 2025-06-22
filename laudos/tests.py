from django.test import TestCase
from datetime import date, timedelta
from .forms import ECGForm
from pacientes.models import Paciente

class ECGFormTests(TestCase):

    def setUp(self):
  
        self.paciente = Paciente.objects.create(
            nome="Teste",
            sexo='M',
            data_nascimento=date(1990, 1, 1)  # Add a valid date
        )

    def test_qt_quadrados_maior_que_15(self):
        data = {
            'paciente': self.paciente.id,
            'data_nascimento': date(2000, 1, 1),
            'sexo': 'M',
            'qt_quadrados': 7,
            'fc_quadrados': 13,
        }
        form = ECGForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("O número de quadrados para QT deve ser entre 1 e 15.", form.errors['__all__'])

    def test_fc_quadrados_maior_que_50(self):
        data = {
            'paciente': self.paciente.id,
            'data_nascimento': date(2000, 1, 1),
            'sexo': 'M',
            'qt_quadrados': 10,
            'fc_quadrados': 50,
        }
        form = ECGForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("O número de quadrados para FC deve ser entre 1 e 50.", form.errors['__all__'])

    def test_status_fc_normal(self):
        data = {
            'paciente': self.paciente.id,
            'data_nascimento': date(1990, 1, 1),
            'sexo': 'M',
            'qt_quadrados': 10,
            'fc_quadrados': 25,  # Vai gerar uma FC ≈ 75 bpm (dentro do intervalo)
        }
        form = ECGForm(data=data)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['fc_status'], 'normal')

    def test_status_fc_anomaly(self):
        data = {
            'paciente': self.paciente.id,
            'data_nascimento': date(1990, 1, 1),
            'sexo': 'M',
            'qt_quadrados': 10,
            'fc_quadrados': 5,  # Vai gerar uma FC ≈ 300 bpm (fora do intervalo)
        }
        form = ECGForm(data=data)
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['fc_status'], 'anomaly')

