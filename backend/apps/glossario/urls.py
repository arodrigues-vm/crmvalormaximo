from rest_framework.routers import DefaultRouter

from .views import TermoViewSet

router = DefaultRouter()
router.register("glossario", TermoViewSet, basename="termo")
urlpatterns = router.urls
