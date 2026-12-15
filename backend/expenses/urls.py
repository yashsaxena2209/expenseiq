from rest_framework.routers import DefaultRouter

from .views import CategoryViewSet, ExpenseViewSet

router = DefaultRouter()
router.register('expenses', ExpenseViewSet, basename='expense')
router.register('categories', CategoryViewSet, basename='category')

urlpatterns = router.urls
