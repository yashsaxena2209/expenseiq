from django.db import transaction
from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .serializers import (
    ChangeEmailSerializer,
    ChangePasswordSerializer,
    DeleteAccountSerializer,
    EmailTokenObtainPairSerializer,
    ProfileSerializer,
    RegisterSerializer,
    UserSerializer,
)


class RegisterView(generics.CreateAPIView):
    """Create an account and return the user plus a token pair (signed in straight away)."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                'user': UserSerializer(user).data,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'


class RefreshView(TokenRefreshView):
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class LogoutView(APIView):
    """Revoke the given refresh token. The short-lived access token expires on its own."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data['refresh'])
            if str(token.get('user_id')) != str(request.user.pk):
                raise TokenError('Token does not belong to this user.')
            token.blacklist()
        except TokenError:
            return Response({'detail': 'Invalid or expired refresh token.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_205_RESET_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    """GET the signed-in user; PATCH their first/last name."""

    http_method_names = ['get', 'patch', 'head', 'options']

    def get_serializer_class(self):
        return ProfileSerializer if self.request.method == 'PATCH' else UserSerializer

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        serializer = ProfileSerializer(self.get_object(), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data)


def revoke_all_refresh_tokens(user):
    """Blacklist every unexpired refresh token of ``user``: signs out all browsers and devices.

    Access tokens are stateless, so one already issued keeps working until it expires
    (ACCESS_TOKEN_LIFETIME, 15 minutes).
    """
    outstanding = OutstandingToken.objects.filter(user=user, blacklistedtoken__isnull=True)
    BlacklistedToken.objects.bulk_create([BlacklistedToken(token=token) for token in outstanding])


class AccountActionView(APIView):
    """Base for password-checked account changes; rate limited separately from sign-in."""

    serializer_class = None
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'account'

    def validated(self, request):
        serializer = self.serializer_class(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data


class ChangePasswordView(AccountActionView):
    """Change password, sign out every other session, and return fresh tokens for this one."""

    serializer_class = ChangePasswordSerializer

    def post(self, request):
        data = self.validated(request)
        user = request.user
        with transaction.atomic():
            user.set_password(data['new_password'])
            user.save(update_fields=['password'])
            revoke_all_refresh_tokens(user)
            refresh = RefreshToken.for_user(user)
        return Response({'access': str(refresh.access_token), 'refresh': str(refresh)})


class ChangeEmailView(AccountActionView):
    serializer_class = ChangeEmailSerializer

    def post(self, request):
        data = self.validated(request)
        user = request.user
        user.email = data['new_email']
        user.save(update_fields=['email'])
        return Response(UserSerializer(user).data)


class SignOutEverywhereView(APIView):
    """Revoke all of the user's refresh tokens, including this browser's."""

    def post(self, request):
        revoke_all_refresh_tokens(request.user)
        return Response(status=status.HTTP_205_RESET_CONTENT)


class DeleteAccountView(AccountActionView):
    """Permanently delete the account and everything it owns (expenses, budgets, custom categories)."""

    serializer_class = DeleteAccountSerializer

    def post(self, request):
        self.validated(request)
        user = request.user
        with transaction.atomic():
            revoke_all_refresh_tokens(user)
            # Expenses go first: they PROTECT their category, and custom categories go with the user.
            user.expenses.all().delete()
            user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
