from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PatientViewSet, VisitViewSet, ClinicalPhotoViewSet

router = DefaultRouter()
router.register(r'patients', PatientViewSet, basename='patient')
router.register(r'visits', VisitViewSet, basename='visit')
router.register(r'photos', ClinicalPhotoViewSet, basename='photo')

urlpatterns = [
    path('', include(router.urls)),
]
