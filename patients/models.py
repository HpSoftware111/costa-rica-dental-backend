"""
Patient and MedicalHistory models.
Patient ID format: YM-YYYY-#### (e.g. YM-2025-0001)
"""
from django.db import models
from django.utils import timezone


def next_patient_number():
    """Next sequential number for current year (YM-YYYY-####)."""
    year = timezone.now().year
    prefix = f"YM-{year}-"
    last = Patient.objects.filter(patient_id__startswith=prefix).order_by('-patient_id').first()
    if last:
        try:
            num = int(last.patient_id.split('-')[-1]) + 1
        except (IndexError, ValueError):
            num = 1
    else:
        num = 1
    return f"{prefix}{num:04d}"


class Patient(models.Model):
    """Paciente - core data with soft delete and timestamps."""

    patient_id = models.CharField(
        'ID Paciente',
        max_length=20,
        unique=True,
        blank=True,
        db_index=True,
    )
    first_name = models.CharField('Nombre', max_length=100, db_index=True)
    last_name = models.CharField('Apellido', max_length=100, db_index=True)
    birth_date = models.DateField('Fecha de nacimiento', null=True, blank=True)
    gender = models.CharField(
        'Género',
        max_length=20,
        choices=[
            ('M', 'Masculino'),
            ('F', 'Femenino'),
            ('O', 'Otro'),
        ],
        blank=True,
    )
    id_document = models.CharField('Cédula/ID', max_length=50, blank=True, db_index=True)
    phone = models.CharField('Teléfono', max_length=30, blank=True, db_index=True)
    email = models.EmailField('Correo', blank=True, db_index=True)
    address = models.TextField('Dirección', blank=True)
    is_active = models.BooleanField('Activo', default=True, db_index=True)
    created_at = models.DateTimeField('Creado', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado', auto_now=True)
    notes = models.TextField('Notas', blank=True)

    class Meta:
        verbose_name = 'Paciente'
        verbose_name_plural = 'Pacientes'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.patient_id:
            self.patient_id = next_patient_number()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.patient_id} - {self.get_full_name()}"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class MedicalHistory(models.Model):
    """Historial médico del paciente (alergias, medicamentos, etc.)."""

    patient = models.OneToOneField(
        Patient,
        on_delete=models.CASCADE,
        related_name='medical_history',
        verbose_name='Paciente',
    )
    allergies = models.TextField('Alergias', blank=True)
    current_medications = models.TextField('Medicamentos actuales', blank=True)
    chronic_conditions = models.TextField('Enfermedades crónicas', blank=True)
    blood_type = models.CharField('Tipo de sangre', max_length=10, blank=True)
    blood_pressure = models.CharField('Presión arterial', max_length=20, blank=True)
    last_medical_update = models.DateField('Última actualización', null=True, blank=True)
    notes = models.TextField('Notas médicas', blank=True)
    created_at = models.DateTimeField('Creado', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado', auto_now=True)

    class Meta:
        verbose_name = 'Historial médico'
        verbose_name_plural = 'Historiales médicos'

    def __str__(self):
        return f"Historial de {self.patient.get_full_name()}"


class Visit(models.Model):
    """Visita del paciente - notas, diagnósticos y tratamientos por fecha."""

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name='visits',
        verbose_name='Paciente',
    )
    visit_date = models.DateField('Fecha de visita', db_index=True)
    notes = models.TextField('Notas de la visita', blank=True)
    diagnosis = models.TextField('Diagnóstico', blank=True)
    treatment = models.TextField('Tratamiento', blank=True)
    signature = models.ImageField(
        'Firma del paciente',
        upload_to='signatures/%Y/%m/',
        null=True,
        blank=True,
        help_text='Firma digital del paciente aprobando las notas'
    )
    created_at = models.DateTimeField('Creado', auto_now_add=True)
    updated_at = models.DateTimeField('Actualizado', auto_now=True)

    class Meta:
        verbose_name = 'Visita'
        verbose_name_plural = 'Visitas'
        ordering = ['-visit_date', '-created_at']
        indexes = [
            models.Index(fields=['patient', '-visit_date']),
        ]

    def __str__(self):
        return f"Visita de {self.patient.get_full_name()} - {self.visit_date}"


class ClinicalPhoto(models.Model):
    """Fotografía clínica asociada a paciente y/o visita."""

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name='clinical_photos',
        verbose_name='Paciente',
    )
    visit = models.ForeignKey(
        Visit,
        on_delete=models.SET_NULL,
        related_name='photos',
        null=True,
        blank=True,
        verbose_name='Visita',
    )
    image = models.ImageField(
        'Imagen',
        upload_to='clinical_photos/%Y/%m/',
    )
    description = models.TextField('Descripción', blank=True)
    uploaded_at = models.DateTimeField('Subido', auto_now_add=True)

    class Meta:
        verbose_name = 'Fotografía clínica'
        verbose_name_plural = 'Fotografías clínicas'
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['patient', '-uploaded_at']),
        ]

    def __str__(self):
        return f"Foto de {self.patient.get_full_name()} - {self.uploaded_at.strftime('%Y-%m-%d')}"
