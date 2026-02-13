from django.contrib import admin
from .models import Patient, MedicalHistory, Visit, ClinicalPhoto


class MedicalHistoryInline(admin.StackedInline):
    model = MedicalHistory
    extra = 0
    verbose_name = 'Historial médico'
    verbose_name_plural = 'Historial médico'


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('patient_id', 'first_name', 'last_name', 'phone', 'is_active', 'created_at')
    list_filter = ('is_active', 'gender')
    search_fields = ('patient_id', 'first_name', 'last_name', 'phone', 'email', 'id_document')
    inlines = [MedicalHistoryInline]
    date_hierarchy = 'created_at'


@admin.register(MedicalHistory)
class MedicalHistoryAdmin(admin.ModelAdmin):
    list_display = ('patient', 'blood_type', 'last_medical_update')
    search_fields = ('patient__patient_id', 'patient__first_name', 'patient__last_name')


@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ('patient', 'visit_date', 'diagnosis', 'has_signature', 'created_at')
    list_filter = ('visit_date', 'created_at')
    search_fields = ('patient__patient_id', 'patient__first_name', 'patient__last_name', 'diagnosis', 'treatment')
    date_hierarchy = 'visit_date'
    readonly_fields = ('created_at', 'updated_at')

    def has_signature(self, obj):
        return bool(obj.signature)
    has_signature.boolean = True
    has_signature.short_description = 'Tiene firma'


@admin.register(ClinicalPhoto)
class ClinicalPhotoAdmin(admin.ModelAdmin):
    list_display = ('patient', 'visit', 'uploaded_at', 'has_description')
    list_filter = ('uploaded_at',)
    search_fields = ('patient__patient_id', 'patient__first_name', 'patient__last_name', 'description')
    date_hierarchy = 'uploaded_at'
    readonly_fields = ('uploaded_at',)

    def has_description(self, obj):
        return bool(obj.description)
    has_description.boolean = True
    has_description.short_description = 'Tiene descripción'
