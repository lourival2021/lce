from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.graphics.shapes import Drawing, Line, String, Circle
from reportlab.graphics import renderPDF
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from datetime import datetime
import math
import os
from django.conf import settings
import io
from PIL import Image as PILImage
import logging

import os
import io
import math
import logging
from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as PlatypusImage
from reportlab.graphics.shapes import Drawing, Circle, Line, String, Image as ShapeImage
from reportlab.lib.enums import TA_CENTER
from PIL import Image as PILImage
import pathlib

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_ecg_report(empresa, paciente, exame, ecg_data, medico_nome, crm, output_path="ecg_report.pdf"):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []

    # Styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        name='Title',
        parent=styles['Heading1'],
        fontSize=18,
        alignment=TA_CENTER,
        spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        name='Subtitle',
        parent=styles['Heading2'],
        fontSize=14,
        alignment=TA_CENTER,
        spaceAfter=12
    )
    section_style = ParagraphStyle(
        name='Section',
        parent=styles['Heading3'],
        fontSize=10,
        fontWeight='bold',
        spaceAfter=6,
        spaceBefore=12
    )
    normal_style = ParagraphStyle(
        name='Normal',
        parent=styles['Normal'],
        fontSize=8,
        leading=10
    )
    footer_style = ParagraphStyle(
        name='Footer',
        parent=styles['Normal'],
        fontSize=6,
        leading=8,
        textColor=colors.HexColor('#555555'),
        alignment=TA_CENTER
    )

    # Header
    elements.append(Paragraph(empresa.get('nome', 'HMMC'), title_style))
    elements.append(Paragraph("LAUDO ELETRÔCARDIOGRAMA", subtitle_style))

    logo_path = empresa.get('logo_path')
    if logo_path and os.path.exists(logo_path):
        logger.info(f"Carregando logo de: {logo_path}")
        logo = PlatypusImage(logo_path, width=60*mm, height=20*mm)
        elements.append(logo)
    else:
        logger.warning(f"Logo não encontrado em: {logo_path}")
        elements.append(Paragraph("Logo não informado", normal_style))
    elements.append(Spacer(1, 6*mm))

    # Patient Info - Solicitante
    elements.append(Paragraph("Solicitante", section_style))
    elements.append(Paragraph(f"<b>Solicitante:</b> {medico_nome or 'Não informado'}", normal_style))
    elements.append(Paragraph(f"<b>CRM:</b> {crm or 'Não informado'}", normal_style))
    elements.append(Spacer(1, 6*mm))

    # Patient Info - Paciente
    elements.append(Paragraph("Informações do Paciente", section_style))
    elements.append(Paragraph(f"<b>Nome:</b> {paciente.get('nome', 'Não informado')}", normal_style))
    patient_data = [
        [
            f"<b>Sexo:</b> {paciente.get('sexo', 'Não informado')}",
            f"<b>Peso:</b> {exame.get('peso', 'Não informado')} kg",
            f"<b>Altura:</b> {exame.get('altura', 'Não informado')} cm"
        ],
        [
            f"<b>Data de Nascimento:</b> {paciente.get('data_nascimento', 'Não informado')}",
            f"<b>Data de Exame:</b> {exame.get('data_exame', 'Não informado')}",
            ""
        ]
    ]
    patient_table = Table(patient_data, colWidths=[100*mm, 60*mm, 60*mm])
    patient_table.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('LEADING', (0, 0), (-1, -1), 10),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    elements.append(patient_table)
    elements.append(Spacer(1, 6*mm))

    # ECG Parameters Table
    elements.append(Paragraph("Exame: ECG", section_style))
    data = [
        ['Parâmetro', 'Valor (Quadrados)', 'Valor Calculado', 'Referência', 'Status'],
        ['Frequência Cardíaca', exame.get('fc_quadrados', 'Não informado'), ecg_data.get('fc', 'Não calculado'), ecg_data.get('fc_ref', '—'), ecg_data.get('fc_status', '').capitalize()],
        ['Intervalo PR', exame.get('pr_quadrados', 'Não informado'), ecg_data.get('pr', 'Não calculado'), ecg_data.get('pr_ref', '—'), ecg_data.get('pr_status', '').capitalize()],
        ['Duração QRS', exame.get('qrs_quadrados', 'Não informado'), ecg_data.get('qrs', 'Não calculado'), ecg_data.get('qrs_ref', '—'), ecg_data.get('qrs_status', '').capitalize()],
        ['Intervalo QT', exame.get('qt_quadrados', 'Não informado'), ecg_data.get('qt', 'Não calculado'), ecg_data.get('qt_ref', '—'), '—'],
        ['Intervalo QTc', exame.get('qt_quadrados', 'Não informado'), f"{ecg_data.get('qtc', 'Não calculado')} (Método: {ecg_data.get('qtc_method', 'Não informado')})", ecg_data.get('qtc_ref', '—'), ecg_data.get('qtc_status', '').capitalize()]
    ]
    table = Table(data, colWidths=[50*mm, 40*mm, 40*mm, 40*mm, 30*mm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a90e2')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('LEADING', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#cccccc')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('TEXTCOLOR', (-1, 1), (-1, 1), colors.blue if ecg_data.get('fc_status') == 'normal' else colors.red),
        ('TEXTCOLOR', (-1, 2), (-1, 2), colors.blue if ecg_data.get('pr_status') == 'normal' else colors.red),
        ('TEXTCOLOR', (-1, 3), (-1, 3), colors.blue if ecg_data.get('qrs_status') == 'normal' else colors.red),
        ('TEXTCOLOR', (-1, 4), (-1, 4), colors.gray),
        ('TEXTCOLOR', (-1, 5), (-1, 5), colors.blue if ecg_data.get('qtc_status') == 'normal' else colors.red),
        ('FONTWEIGHT', (-1, 1), (-1, -1), 'BOLD')
    ]))
    elements.append(table)
    elements.append(Spacer(1, 6*mm))

    # Conclusion
    elements.append(Paragraph("Laudo", section_style))
    elements.append(Paragraph(exame.get('laudo', 'Não informado'), normal_style))
    elements.append(Spacer(1, 6*mm))

    # Graphical Representation
    elements.append(Paragraph("Representação Gráfica", section_style))
    drawing = Drawing(100*mm, 100*mm)
    drawing.add(Circle(50*mm, 50*mm, 25*mm, strokeColor=colors.black, fillColor=None))

    # Localizar imagem heart.png
    heart_image_path = pathlib.Path(settings.BASE_DIR) / 'app_ecg' / 'static' / 'ecg' / 'models' / 'heart.png'
    logger.info(f"Tentando carregar heart.png de: {heart_image_path}")

    if heart_image_path.exists():
        try:
            pil_img = PILImage.open(heart_image_path)
            logger.info(f"Imagem carregada: formato={pil_img.format}, tamanho={pil_img.size}")
            angle = ecg_data.get('eixo_cardiaco_angulo', 0)
            rotated_img = pil_img.rotate(-angle, expand=True)

            tmp_img_path = pathlib.Path(settings.BASE_DIR) / 'tmp_heart.png'
            rotated_img.save(tmp_img_path, format='PNG')

            heart_img_shape = ShapeImage(35*mm, 35*mm, 30*mm, 30*mm, str(tmp_img_path))
            drawing.add(heart_img_shape)
            logger.info(f"Imagem heart.png rotacionada em {angle} graus")
        except Exception as e:
            logger.error(f"Erro ao processar heart.png: {e}")
            drawing.add(Line(50*mm, 50*mm, 50*mm, 75*mm, strokeColor=colors.black))
    else:
        logger.warning(f"Imagem heart.png não encontrada.")
        drawing.add(Line(50*mm, 50*mm, 50*mm, 75*mm, strokeColor=colors.black))

    # Cardiac axis lines
    radius = 20*mm
    angles = [-150, -120, -90, -60, -30, 0, 30, 60, 90, 120, 150, 180]
    labels = {
        -150: '-150° (aVR)', -120: '-120°', -90: '-90°', -60: '-60°', -30: '-30° (aVL)',
        0: '0° (DI)', 30: '+30°', 60: '+60° (DII)', 90: '+90° (aVF)', 120: '+120° (DIII)',
        150: '+150°', 180: '180°'
    }
    for angle in angles:
        rad = math.radians(angle)
        x_end = 50*mm + radius * math.cos(rad)
        y_end = 50*mm + radius * math.sin(rad)
        drawing.add(Line(50*mm, 50*mm, x_end, y_end, strokeColor=colors.black, strokeWidth=0.5))
        label_radius = 25*mm
        label_x = 50*mm + label_radius * math.cos(rad)
        label_y = 50*mm + label_radius * math.sin(rad)
        drawing.add(String(label_x, label_y, labels[angle], fontSize=6, fillColor=colors.black, textAnchor='middle'))

    # Cardiac axis arrow
    angle = ecg_data.get('eixo_cardiaco_angulo', 0) + 90
    arrow_length = 25*mm
    arrow_x = 50*mm + arrow_length * math.cos(math.radians(angle))
    arrow_y = 50*mm + arrow_length * math.sin(math.radians(angle))
    drawing.add(Line(50*mm, 50*mm, arrow_x, arrow_y, strokeColor=colors.red, strokeWidth=2))

    elements.append(drawing)
    elements.append(Spacer(1, 6*mm))

    # Footer
    elements.append(Paragraph(f"Dr. {medico_nome or 'Não informado'} | CRM: {crm or 'Não informado'}", footer_style))
    elements.append(Paragraph(f"<link href='https://www.lce.com.br' color='#005566'>www.lce.com.br</link> | Email: <link href='mailto:{empresa.get('email', 'contato@lce.com.br')}' color='#005566'>{empresa.get('email', 'contato@lce.com.br')}</link>", footer_style))
    elements.append(Paragraph(f"{empresa.get('rua', 'Rua não informada')}, Nº: {empresa.get('numero', 'S/N')}, Bairro: {empresa.get('bairro', 'Bairro não informado')}, Cidade: {empresa.get('cidade', 'Cidade não informada')}/{empresa.get('estado', 'UF')}, Cep: {empresa.get('cep', 'Não informado')}", footer_style))
    elements.append(Paragraph(f"Relatório gerado em {exame.get('data_exame', 'Não informado')}", footer_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer
