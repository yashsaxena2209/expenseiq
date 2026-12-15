"""Ownership enforcement shared by every user-data endpoint.

Use both on any view that exposes user-owned records:

    class BudgetViewSet(OwnerScopedMixin, viewsets.ModelViewSet):
        queryset = Budget.objects.all()
        owner_field = 'user'                # or e.g. 'expense__user'

``OwnerScopedMixin`` filters every query to the signed-in user, so other users'
records behave as if they don't exist (404). ``IsOwner`` re-checks each object as
a second line of defence in case a view's queryset is changed by mistake.
"""

from functools import reduce

from rest_framework import permissions


def _resolve(obj, path):
    return reduce(getattr, path.split('__'), obj)


class IsOwner(permissions.BasePermission):
    message = 'You do not have access to this record.'

    def has_object_permission(self, request, view, obj):
        owner_field = getattr(view, 'owner_field', 'user')
        return _resolve(obj, owner_field) == request.user


class OwnerScopedMixin:
    owner_field = 'user'
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_queryset(self):
        return super().get_queryset().filter(**{self.owner_field: self.request.user})

    def perform_create(self, serializer):
        # Only direct ownership (owner_field without '__') can be set on create.
        if '__' in self.owner_field:
            serializer.save()
        else:
            serializer.save(**{self.owner_field: self.request.user})
