from rest_framework.routers import DefaultRouter

from .views import FailedTaskViewSet, FailureFingerprintViewSet

router = DefaultRouter()
router.register("fingerprints", FailureFingerprintViewSet, basename="fingerprint")
router.register("tasks", FailedTaskViewSet, basename="task")

urlpatterns = router.urls
