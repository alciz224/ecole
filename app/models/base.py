from django.db import models
from django.utils import timezone
class AuditModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        'app.CustomUser', null=True, blank=True, on_delete=models.SET_NULL, related_name="created_%(class)s"
    )
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        'app.CustomUser', null=True, blank=True, on_delete=models.SET_NULL, related_name="updated_%(class)s"
    )
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(

        'app.CustomUser', null=True, blank=True, on_delete=models.SET_NULL, related_name="deleted_%(class)s"
    )
    is_deleted = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True

    def delete(self, user=None, hard=False):
        if hard:
            return super().delete()
        self.is_deleted = True
        self.is_active = False
        self.deleted_at = timezone.now()
        if user:
            self.deleted_by = user
        self.save()


