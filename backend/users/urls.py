from django.urls import path

from .views import (
    ChangeEmailView,
    ChangePasswordView,
    DeleteAccountView,
    LoginView,
    LogoutView,
    MeView,
    RefreshView,
    RegisterView,
    SignOutEverywhereView,
)

app_name = 'auth'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('refresh/', RefreshView.as_view(), name='refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('me/', MeView.as_view(), name='me'),
    path('password/', ChangePasswordView.as_view(), name='change-password'),
    path('email/', ChangeEmailView.as_view(), name='change-email'),
    path('sign-out-everywhere/', SignOutEverywhereView.as_view(), name='sign-out-everywhere'),
    path('delete-account/', DeleteAccountView.as_view(), name='delete-account'),
]
