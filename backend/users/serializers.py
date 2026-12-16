from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import UserManager

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'date_joined')
        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False, style={'input_type': 'password'})

    class Meta:
        model = User
        fields = ('email', 'password', 'first_name', 'last_name')
        extra_kwargs = {
            'first_name': {'required': False},
            'last_name': {'required': False},
            # Uniqueness is checked case-insensitively in validate_email.
            'email': {'validators': []},
        }

    def validate_email(self, value):
        email = UserManager.normalize_email(value)
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        return email

    def validate(self, attrs):
        # Run Django's password validators, including similarity to the email/name.
        candidate = User(
            email=attrs.get('email', ''),
            first_name=attrs.get('first_name', ''),
            last_name=attrs.get('last_name', ''),
        )
        try:
            validate_password(attrs['password'], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password': list(exc.messages)})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Login with email + password. Email matching ignores case."""

    def validate(self, attrs):
        attrs[self.username_field] = UserManager.normalize_email(attrs.get(self.username_field))
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data


class ProfileSerializer(serializers.ModelSerializer):
    """Edit the display name. Email and password have their own password-checked endpoints."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name')
        extra_kwargs = {'first_name': {'required': False}, 'last_name': {'required': False}}


class CurrentPasswordMixin:
    """Adds a ``current_password`` check against the signed-in user."""

    def validate_current_password(self, value):
        if not self.context['request'].user.check_password(value):
            raise serializers.ValidationError('Your current password is incorrect.')
        return value


class ChangePasswordSerializer(CurrentPasswordMixin, serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = self.context['request'].user
        if attrs['new_password'] == attrs['current_password']:
            raise serializers.ValidationError({'new_password': ['Choose a password you are not already using.']})
        try:
            validate_password(attrs['new_password'], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'new_password': list(exc.messages)})
        return attrs


class ChangeEmailSerializer(CurrentPasswordMixin, serializers.Serializer):
    new_email = serializers.EmailField()
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_new_email(self, value):
        email = UserManager.normalize_email(value)
        user = self.context['request'].user
        if email == user.email:
            raise serializers.ValidationError('That is already your email address.')
        if User.objects.filter(email=email).exclude(pk=user.pk).exists():
            raise serializers.ValidationError('An account with this email already exists.')
        return email


class DeleteAccountSerializer(CurrentPasswordMixin, serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
