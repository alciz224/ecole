from .public import urlpatterns as public_urlpatterns
from .private import urlpatterns as private_urlpatterns
from .auth import urlpatterns as auth_url_patterns


app_name = 'app'

urlpatterns = [
    *public_urlpatterns,
    *private_urlpatterns,
    *auth_url_patterns
    
]