from rest_framework import serializers
from .models import Patient, MedicalHistory, Visit, ClinicalPhoto


class MedicalHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicalHistory
        fields = [
            'id', 'allergies', 'current_medications', 'chronic_conditions',
            'blood_type', 'blood_pressure', 'last_medical_update', 'notes',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']


class PatientSerializer(serializers.ModelSerializer):
    medical_history = serializers.SerializerMethodField()

    class Meta:
        model = Patient
        fields = [
            'id', 'patient_id', 'first_name', 'last_name', 'birth_date', 'gender',
            'id_document', 'phone', 'email', 'address', 'is_active', 'notes',
            'created_at', 'updated_at', 'medical_history',
        ]
        read_only_fields = ['patient_id', 'created_at', 'updated_at']
        extra_kwargs = {'email': {'allow_blank': True, 'required': False}}

    def get_medical_history(self, obj):
        try:
            return MedicalHistorySerializer(obj.medical_history).data
        except MedicalHistory.DoesNotExist:
            return None

    def to_internal_value(self, data):
        # Normalize empty strings to None; accept ISO datetime and convert to date-only (YYYY-MM-DD)
        data = dict(data)
        bd = data.get('birth_date')
        if bd == '':
            data['birth_date'] = None
        elif isinstance(bd, str) and 'T' in bd:
            data['birth_date'] = bd[:10]
        if 'medical_history' in data and isinstance(data['medical_history'], dict):
            mh = dict(data['medical_history'])
            if mh.get('last_medical_update') == '':
                mh['last_medical_update'] = None
            elif isinstance(mh.get('last_medical_update'), str) and 'T' in mh['last_medical_update']:
                mh['last_medical_update'] = mh['last_medical_update'][:10]
            data['medical_history'] = mh
        ret = super().to_internal_value(data)
        if 'medical_history' in data:
            ret['medical_history'] = data['medical_history']
        return ret

    def create(self, validated_data):
        mh_data = validated_data.pop('medical_history', None)
        if mh_data is not None:
            # Remove read-only/extra keys and normalize empty date
            mh_data = {k: v for k, v in mh_data.items() if k in [
                'allergies', 'current_medications', 'chronic_conditions',
                'blood_type', 'blood_pressure', 'last_medical_update', 'notes',
            ]}
            if mh_data.get('last_medical_update') == '':
                mh_data['last_medical_update'] = None
            mh_ser = MedicalHistorySerializer(data=mh_data)
            mh_ser.is_valid(raise_exception=True)
            mh_data = mh_ser.validated_data
        patient = Patient.objects.create(**validated_data)
        if mh_data is not None:
            MedicalHistory.objects.create(patient=patient, **mh_data)
        return patient

    def update(self, instance, validated_data):
        mh_data = validated_data.pop('medical_history', None)
        if mh_data is not None:
            mh_data = {k: v for k, v in mh_data.items() if k in [
                'allergies', 'current_medications', 'chronic_conditions',
                'blood_type', 'blood_pressure', 'last_medical_update', 'notes',
            ]}
            if mh_data.get('last_medical_update') == '':
                mh_data['last_medical_update'] = None
            mh_ser = MedicalHistorySerializer(data=mh_data)
            mh_ser.is_valid(raise_exception=True)
            mh_data = mh_ser.validated_data
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if mh_data is not None:
            mh, _ = MedicalHistory.objects.get_or_create(patient=instance)
            for attr, value in mh_data.items():
                setattr(mh, attr, value)
            mh.save()
        return instance


class VisitSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    patient_id = serializers.CharField(source='patient.patient_id', read_only=True)
    signature_url = serializers.SerializerMethodField()

    class Meta:
        model = Visit
        fields = [
            'id', 'patient', 'patient_name', 'patient_id',
            'visit_date', 'notes', 'diagnosis', 'treatment',
            'signature', 'signature_url',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']

    def get_signature_url(self, obj):
        if obj.signature:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.signature.url)
            return obj.signature.url
        return None

    def to_internal_value(self, data):
        # Normalize multipart form data: QueryDict and HTML form input can yield
        # list values (e.g. getlist); flatten to single values for the serializer.
        request = self.context.get('request')
        if hasattr(data, 'getlist'):
            normalized = {}
            for key in data:
                if key not in normalized:
                    val = data.getlist(key) if hasattr(data, 'getlist') else data.get(key)
                    if isinstance(val, list):
                        normalized[key] = val[0] if len(val) == 1 else val
                    else:
                        normalized[key] = val
            # Ensure file fields come from FILES when present (multipart)
            if request and request.FILES:
                for key in list(normalized.keys()):
                    if key in request.FILES:
                        normalized[key] = request.FILES[key]
            data = normalized
        else:
            data = dict(data)
            for key in list(data.keys()):
                val = data[key]
                if isinstance(val, list) and len(val) == 1:
                    data[key] = val[0]

        # Handle date normalization
        visit_date = data.get('visit_date')
        if visit_date == '':
            data['visit_date'] = None
        elif isinstance(visit_date, str) and 'T' in visit_date:
            data['visit_date'] = visit_date[:10]
        elif isinstance(visit_date, list) and len(visit_date) == 1:
            data['visit_date'] = visit_date[0]

        return super().to_internal_value(data)


class ClinicalPhotoSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    patient_name = serializers.CharField(source='patient.get_full_name', read_only=True)
    patient_id = serializers.CharField(source='patient.patient_id', read_only=True)
    visit_date = serializers.DateField(source='visit.visit_date', read_only=True)

    class Meta:
        model = ClinicalPhoto
        fields = [
            'id', 'patient', 'patient_name', 'patient_id',
            'visit', 'visit_date',
            'image', 'image_url', 'description',
            'uploaded_at',
        ]
        read_only_fields = ['uploaded_at']

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None
