"""
Auth views: register, login, logout, profile (me).
Reference: AI_CONTEXT.md Section 11.3 (Auth endpoints), Section 11.4 (Response format)
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema
from django.utils.decorators import method_decorator
from django_ratelimit.decorators import ratelimit

from config.api_response import success_response, error_response
from .serializers import UserSerializer, RegisterSerializer, LoginSerializer


class RegisterView(APIView):
    """POST /auth/register/ — Register new user, returns tokens."""
    permission_classes = [AllowAny]

    @extend_schema(request=RegisterSerializer, responses={201: UserSerializer})
    @method_decorator(ratelimit(key='ip', rate='3/m', method='POST', block=True))
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = RefreshToken.for_user(user)
        return success_response(
            data={
                'user': UserSerializer(user).data,
                'tokens': {
                    'access': str(tokens.access_token),
                    'refresh': str(tokens),
                },
            },
            message='Registration successful.',
            status_code=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """POST /auth/login/ — Login, returns access + refresh tokens."""
    permission_classes = [AllowAny]

    @extend_schema(request=LoginSerializer, responses={200: UserSerializer})
    @method_decorator(ratelimit(key='ip', rate='5/m', method='POST', block=True))
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        tokens = RefreshToken.for_user(user)
        return success_response(
            data={
                'user': UserSerializer(user).data,
                'tokens': {
                    'access': str(tokens.access_token),
                    'refresh': str(tokens),
                },
            },
            message='Login successful.',
        )


class LogoutView(APIView):
    """POST /auth/logout/ — Blacklist the refresh token."""

    @extend_schema(request=None, responses={200: None})
    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return error_response(
                errors={'refresh': ['Refresh token is required.']},
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return success_response(message='Logout successful.')
        except Exception:
            return error_response(
                errors={'refresh': ['Invalid or expired token.']},
                status_code=status.HTTP_400_BAD_REQUEST,
            )


class MeView(APIView):
    """GET/PATCH /auth/me/ — Get or update current user profile."""

    @extend_schema(responses={200: UserSerializer})
    def get(self, request):
        return success_response(data=UserSerializer(request.user).data)

    @extend_schema(request=UserSerializer, responses={200: UserSerializer})
    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(
            data=serializer.data,
            message='Profile updated.',
        )
