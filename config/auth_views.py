"""
Auth API: login, logout, current user (session-based).
"""
from django.contrib.auth import login, logout, get_user_model
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from rest_framework import status
from rest_framework.decorators import permission_classes, authentication_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

User = get_user_model()


@method_decorator(ensure_csrf_cookie, name='get')
class CSRFView(APIView):
    """GET /api/auth/csrf/ - returns nothing; sets CSRF cookie for same-origin requests."""
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({})


class LoginView(APIView):
    """POST /api/auth/login/ - username, password; sets session."""
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username', '').strip()
        password = request.data.get('password', '')
        if not username or not password:
            return Response(
                {'detail': 'Usuario y contraseña requeridos.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response(
                {'detail': 'Usuario o contraseña incorrectos.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.check_password(password):
            return Response(
                {'detail': 'Usuario o contraseña incorrectos.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {'detail': 'Cuenta desactivada.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        login(request, user)
        return Response({
            'user': {
                'id': user.pk,
                'username': user.username,
                'email': user.email or '',
            },
        })


class RegisterView(APIView):
    """POST /api/auth/register/ - username, password, optional email; creates user and logs in."""
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username', '').strip()
        password = request.data.get('password', '')
        email = (request.data.get('email') or '').strip()

        if not username:
            return Response(
                {'detail': 'El usuario es requerido.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not password:
            return Response(
                {'detail': 'La contraseña es requerida.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if User.objects.filter(username=username).exists():
            return Response(
                {'detail': 'Ese nombre de usuario ya existe.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email or '',
        )
        login(request, user)
        return Response({
            'user': {
                'id': user.pk,
                'username': user.username,
                'email': user.email or '',
            },
        }, status=status.HTTP_201_CREATED)


class LogoutView(APIView):
    """POST /api/auth/logout/ - clears session."""

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """GET /api/auth/me/ - current user or 401."""

    def get(self, request):
        if not request.user.is_authenticated:
            return Response(
                {'detail': 'No autenticado.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        user = request.user
        return Response({
            'user': {
                'id': user.pk,
                'username': user.username,
                'email': user.email or '',
            },
        })
