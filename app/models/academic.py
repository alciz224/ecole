from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db.models import Q, F
from .base import AuditModel

class AcademicYear(AuditModel):
    name = models.CharField(max_length=50, unique=True)
    start_year = models.PositiveIntegerField()
    end_year = models.PositiveIntegerField()
    is_current = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=Q(end_year=F("start_year") + 1),
                name="chk_academic_year_logic"
            ),
            models.CheckConstraint(
                check=Q(start_year__gte=2000, start_year__lte=2100),
                name="chk_academic_year_range"
            ),
            models.CheckConstraint(
                check=~(Q(is_active=True) & Q(is_deleted=True)),
                name="chk_academic_year_active_not_deleted"
            )
        ]

    def __str__(self):
        return self.name


class Category(AuditModel):
    CHOISES = (
        ('PRIMAIRE', 'Primaire'),
        ('COLLEGE', 'College'),
        ('LYCEE', 'Lycee')
    )
    name = models.CharField(max_length=100, blank=False, null=False, choices=CHOISES)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE)
    has_tracks = models.BooleanField(default=False)
    order_number = models.PositiveIntegerField(unique=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['name', 'academic_year'],
                name='uq_category_name_year'
                ),
            models.UniqueConstraint(
                fields=['academic_year', 'order_number'],
                name='uq_category_year_order'
                ),
            models.CheckConstraint(
                check=Q(order_number__gt=0),
                name="chk_category_order_positive"
            ),
            models.CheckConstraint(
                check=~Q(name=""),
                name="chk_category_name_not_empty"
            ),
            models.CheckConstraint(
                check=~(Q(is_active=True) & Q(is_deleted=True)),
                name="chk_category_active_not_deleted"
            )
        ]

    def __str__(self):
        return self.name

class Term(AuditModel):
    name = models.CharField(max_length=50,)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    order_number = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(12)]
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["name", "category"],
                name="uq_term_name_category"
            ),
            models.UniqueConstraint(
                fields=["category", "order_number"],
                name="uq_term_category_order"
            ),
            models.CheckConstraint(
                check=Q(order_number__gt=0),
                name="chk_term_order_positive"
            ),
            models.CheckConstraint(
                check=~(Q(is_active=True) & Q(is_deleted=True)),
                name="chk_term_active_not_deleted"
            ),
        ]
        indexes = [
            models.Index(fields=["order_number"], name="idx_term_order")
        ]

    def __str__(self):
        return self.name



class CategoryLevel(AuditModel):
    CHOICES = (
        ('1ere', '1ere'),
        ('2eme', '2eme')
        #  '3eme', '4eme', '5eme', '6eme', '7eme', '8eme', '9eme', '10eme', '11eme', '12eme', 'Tle'
    )
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="levels")
    name = models.CharField(max_length=50, choices=CHOICES)
    order_number = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["name", "category"],
                name="uq_category_level_name_category"
            ),
            models.UniqueConstraint(
                fields=["order_number", "category"],
                name="uq_category_level_order_category"
            ),
            models.UniqueConstraint(
                fields=["order_number", "category", "name"],
                name="uq_category_level_order_category_name-"
            ),
            models.CheckConstraint(
                check=Q(order_number__gt=0),
                name="chk_category_level_order_positive"
            ),
            models.CheckConstraint(
                check=~Q(name=""),
                name="chk_category_level_name_not_empty"
            ),
            models.CheckConstraint(
                check=~(Q(is_active=True) & Q(is_deleted=True)),
                name="chk_category_level_active_not_deleted"
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.category.name})"

class CategoryTrack(AuditModel):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="tracks")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, validators=[RegexValidator(r'^[A-Z]{2,10}$')])

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["name", "category"],
                name="uq_category_track_name_category"
            ),
            models.UniqueConstraint(
                fields=["code", "category"],
                name="uq_category_track_code_category"
            ),
            models.CheckConstraint(
                check=~Q(name=""),
                name="chk_category_track_name_not_empty"
            ),
            models.CheckConstraint(
                check=~(Q(is_active=True) & Q(is_deleted=True)),
                name="chk_category_track_active_not_deleted"
            )
        ]

    def clean(self):
        if not self.category.has_tracks:
            raise ValidationError("Cette catégorie ne peut avoir une option!")
        


    def __str__(self):
        return f"{self.code} - {self.name}"

class Subject(AuditModel):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(
        max_length=20,
        unique=True,
        validators=[RegexValidator(r'^[A-Z0-9]{2,20}$')]
    )
    description = models.TextField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=~Q(name=""),
                name="chk_subject_name_not_empty"
            ),
            models.CheckConstraint(
                check=~(Q(is_active=True) & Q(is_deleted=True)),
                name="chk_subject_active_not_deleted"
            )
        ]

    def __str__(self):
        return self.name

class MarkType(AuditModel):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(
        max_length=20,
        unique=True,
        validators=[RegexValidator(r'^[A-Z0-9_]{2,20}$')]
    )
    is_academic = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=~Q(name=""),
                name="chk_mark_type_name_not_empty"
            ),
            models.CheckConstraint(
                check=~(Q(is_active=True) & Q(is_deleted=True)),
                name="chk_mark_type_active_not_deleted"
            )
        ]

    def __str__(self):
        return self.name

