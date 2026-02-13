from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.http import HttpResponse
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from io import BytesIO
from datetime import datetime

from .models import Patient, Visit, ClinicalPhoto
from .serializers import PatientSerializer, VisitSerializer, ClinicalPhotoSerializer


class PatientViewSet(viewsets.ModelViewSet):
    """
    CRUD for patients. List is paginated (20 per page).
    DELETE performs soft delete (is_active=False).
    """
    serializer_class = PatientSerializer
    queryset = Patient.objects.filter(is_active=True).order_by('-created_at')

    def get_queryset(self):
        qs = Patient.objects.filter(is_active=True)
        q = self.request.query_params.get('q', '').strip()
        if q:
            qs = qs.filter(
                Q(patient_id__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(phone__icontains=q)
                | Q(email__icontains=q)
                | Q(id_document__icontains=q)
            )
        
        # Handle ordering parameter
        ordering = self.request.query_params.get('ordering', None)
        if ordering:
            # Remove leading '-' to check field name
            field = ordering.lstrip('-')
            # For fullName, sort by first_name then last_name
            if field == 'fullName':
                if ordering.startswith('-'):
                    return qs.order_by('-first_name', '-last_name')
                else:
                    return qs.order_by('first_name', 'last_name')
            # For other fields, use the ordering as-is
            return qs.order_by(ordering)
        
        # Default ordering
        return qs.order_by('-created_at')

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()

    @action(detail=True, methods=['get'], url_path='pdf')
    def generate_pdf(self, request, pk=None):
        """Generate PDF report for patient"""
        patient = self.get_object()
        visits = Visit.objects.filter(patient=patient).order_by('-visit_date')
        photos = ClinicalPhoto.objects.filter(patient=patient).order_by('-uploaded_at')[:10]  # Limit to 10 photos

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        story = []
        styles = getSampleStyleSheet()

        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#2F9FD6'),
            spaceAfter=30,
            alignment=TA_CENTER,
        )

        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#5BB8E8'),
            spaceAfter=12,
            spaceBefore=12,
        )

        # Title
        story.append(Paragraph(f"Reporte de Paciente - {patient.get_full_name()}", title_style))
        story.append(Spacer(1, 0.2 * inch))

        # Patient Information
        story.append(Paragraph("Información del Paciente", heading_style))
        patient_data = [
            ['ID Paciente:', patient.patient_id],
            ['Nombre:', patient.get_full_name()],
            ['Fecha de Nacimiento:', str(patient.birth_date) if patient.birth_date else 'N/A'],
            ['Género:', dict([('M', 'Masculino'), ('F', 'Femenino'), ('O', 'Otro')]).get(patient.gender, 'N/A') if patient.gender else 'N/A'],
            ['Teléfono:', patient.phone or 'N/A'],
            ['Email:', patient.email or 'N/A'],
            ['Dirección:', patient.address or 'N/A'],
        ]
        patient_table = Table(patient_data, colWidths=[2 * inch, 4 * inch])
        patient_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#E3F2FD')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ]))
        story.append(patient_table)
        story.append(Spacer(1, 0.3 * inch))

        # Medical History
        try:
            mh = patient.medical_history
            if mh and (mh.allergies or mh.current_medications or mh.chronic_conditions):
                story.append(Paragraph("Historial Médico", heading_style))
                mh_data = []
                if mh.allergies:
                    mh_data.append(['Alergias:', mh.allergies])
                if mh.current_medications:
                    mh_data.append(['Medicamentos:', mh.current_medications])
                if mh.chronic_conditions:
                    mh_data.append(['Condiciones Crónicas:', mh.chronic_conditions])
                if mh.blood_type:
                    mh_data.append(['Tipo de Sangre:', mh.blood_type])
                if mh_data:
                    mh_table = Table(mh_data, colWidths=[2 * inch, 4 * inch])
                    mh_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#E8F5E9')),
                        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 10),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                        ('TOPPADDING', (0, 0), (-1, -1), 6),
                        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                    ]))
                    story.append(mh_table)
                    story.append(Spacer(1, 0.3 * inch))
        except:
            pass

        # Visits Timeline
        if visits.exists():
            story.append(Paragraph("Historial de Visitas", heading_style))
            for visit in visits:
                visit_date = visit.visit_date.strftime('%d de %B de %Y')
                story.append(Paragraph(f"<b>Fecha: {visit_date}</b>", styles['Heading3']))
                story.append(Spacer(1, 0.1 * inch))
                
                if visit.diagnosis:
                    story.append(Paragraph(f"<b>Diagnóstico:</b> {visit.diagnosis}", styles['Normal']))
                    story.append(Spacer(1, 0.1 * inch))
                
                if visit.treatment:
                    story.append(Paragraph(f"<b>Tratamiento:</b> {visit.treatment}", styles['Normal']))
                    story.append(Spacer(1, 0.1 * inch))
                
                if visit.notes:
                    story.append(Paragraph(f"<b>Notas:</b> {visit.notes}", styles['Normal']))
                    story.append(Spacer(1, 0.1 * inch))
                
                if visit.signature:
                    story.append(Paragraph("<b>Firma del Paciente:</b> ✓", styles['Normal']))
                
                story.append(Spacer(1, 0.2 * inch))
                story.append(Paragraph("<i>─────────────────────────────────────────</i>", styles['Normal']))
                story.append(Spacer(1, 0.2 * inch))
        else:
            story.append(Paragraph("No hay visitas registradas.", styles['Normal']))
            story.append(Spacer(1, 0.3 * inch))

        # Footer
        story.append(Spacer(1, 0.3 * inch))
        story.append(Paragraph(f"<i>Generado el {datetime.now().strftime('%d de %B de %Y a las %H:%M')}</i>", 
                              ParagraphStyle('Footer', parent=styles['Normal'], alignment=TA_CENTER, fontSize=8)))

        doc.build(story)
        buffer.seek(0)
        
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="paciente_{patient.patient_id}_{datetime.now().strftime("%Y%m%d")}.pdf"'
        return response

    @action(detail=False, methods=['get'], url_path='search')
    def search(self, request):
        """GET /api/patients/search/?q=... - same as list with ?q= for convenience."""
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class VisitViewSet(viewsets.ModelViewSet):
    """
    CRUD for patient visits. List filtered by patient_id.
    """
    serializer_class = VisitSerializer
    queryset = Visit.objects.all()

    def get_queryset(self):
        qs = Visit.objects.all()
        patient_id = self.request.query_params.get('patient', None)
        if patient_id:
            qs = qs.filter(patient_id=patient_id)
        return qs.order_by('-visit_date', '-created_at')

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    @action(detail=False, methods=['get'], url_path='patient/(?P<patient_id>[^/.]+)')
    def by_patient(self, request, patient_id=None):
        """GET /api/visits/patient/:id/ - Get all visits for a patient"""
        visits = Visit.objects.filter(patient_id=patient_id).order_by('-visit_date', '-created_at')
        serializer = self.get_serializer(visits, many=True)
        return Response(serializer.data)


class ClinicalPhotoViewSet(viewsets.ModelViewSet):
    """
    CRUD for clinical photos. List filtered by patient_id and/or visit_id.
    """
    serializer_class = ClinicalPhotoSerializer
    queryset = ClinicalPhoto.objects.all()

    def get_queryset(self):
        qs = ClinicalPhoto.objects.all()
        patient_id = self.request.query_params.get('patient', None)
        visit_id = self.request.query_params.get('visit', None)
        if patient_id:
            qs = qs.filter(patient_id=patient_id)
        if visit_id:
            qs = qs.filter(visit_id=visit_id)
        return qs.order_by('-uploaded_at')

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    @action(detail=False, methods=['get'], url_path='patient/(?P<patient_id>[^/.]+)')
    def by_patient(self, request, patient_id=None):
        """GET /api/photos/patient/:id/ - Get all photos for a patient"""
        photos = ClinicalPhoto.objects.filter(patient_id=patient_id).order_by('-uploaded_at')
        serializer = self.get_serializer(photos, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='visit/(?P<visit_id>[^/.]+)')
    def by_visit(self, request, visit_id=None):
        """GET /api/photos/visit/:id/ - Get all photos for a visit"""
        photos = ClinicalPhoto.objects.filter(visit_id=visit_id).order_by('-uploaded_at')
        serializer = self.get_serializer(photos, many=True)
        return Response(serializer.data)
