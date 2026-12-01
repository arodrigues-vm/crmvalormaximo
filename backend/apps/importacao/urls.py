from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("importacao/lotes", views.LoteViewSet, basename="importacao-lote")
router.register("importacao/modelos", views.ModeloViewSet, basename="importacao-modelo")
urlpatterns = router.urls
