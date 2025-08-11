from .public import urlpatterns as public_urlpatterns
from .private import urlpatterns as private_urlpatterns

urlpatterns = [
    *public_urlpatterns,
    *private_urlpatterns,
]