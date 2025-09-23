
# domain/geography/models.py
from django.db import models
from django.utils.translation import gettext_lazy as _
from .base import AuditModel

class Region(AuditModel):
    nom = models.CharField(_("Nom de la région"), max_length=100, unique=True)

    class Meta:
        verbose_name = _("Région")
        verbose_name_plural = _("Régions")

    def __str__(self):
        return self.nom


class Prefecture(AuditModel):
    nom = models.CharField(_("Nom de la préfecture"), max_length=100)
    region = models.ForeignKey("app.Region", on_delete=models.CASCADE, related_name="prefectures")

    class Meta:
        verbose_name = _("Préfecture")
        verbose_name_plural = _("Préfectures")
        unique_together = ("nom", "region")

    def __str__(self):
        return f"{self.nom} ({self.region.nom})"


class SousPrefecture(AuditModel):
    class Type(models.TextChoices):
        URBAINE = "urbaine", _("Urbaine")
        RURALE = "rurale", _("Rurale")

    nom = models.CharField(_("Nom de la sous-préfecture / commune"), max_length=100)
    prefecture = models.ForeignKey("app.Prefecture", on_delete=models.CASCADE, related_name="sous_prefectures")
    type = models.CharField(_("Type"), max_length=10, choices=Type.choices)

    class Meta:
        verbose_name = _("Sous-préfecture / Commune")
        verbose_name_plural = _("Sous-préfectures / Communes")
        unique_together = ("nom", "prefecture")

    def __str__(self):
        return f"{self.nom} ({self.prefecture.nom})"


class Quartier(AuditModel):
    class Type(models.TextChoices):
        QUARTIER = "quartier", _("Quartier")
        DISTRICT = "district", _("District")

    nom = models.CharField(_("Nom du quartier ou district"), max_length=100)
    sous_prefecture = models.ForeignKey("app.SousPrefecture", on_delete=models.CASCADE, related_name="quartiers")
    type = models.CharField(_("Type"), max_length=10, choices=Type.choices)

    class Meta:
        verbose_name = _("Quartier / District")
        verbose_name_plural = _("Quartiers / Districts")
        unique_together = ("nom", "sous_prefecture")

    def __str__(self):
        return f"{self.nom} ({self.type}) - {self.sous_prefecture.nom}"
