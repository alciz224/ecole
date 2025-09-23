from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db.models import Q, F
from .base import AuditModel

class Enrollment(AuditModel):
    STATUS_CHOICES = [
        ('active', 'Actif'),
        ('transferred', 'Transféré'),
        ('expelled', 'Expulsé'),
        ('graduated', 'Diplômé'),
        ('dropped', 'Abandon'),
    ]
    
    classroom = models.ForeignKey("app.Classroom", on_delete=models.RESTRICT, related_name="enrollments")
    student = models.ForeignKey("app.Student", on_delete=models.SET_NULL, null=True, blank=True, related_name="enrollments")
    classroom_enroll_id = models.CharField(
        max_length=20,
        validators=[RegexValidator(r'^[A-Z0-9]{3,5}-\d{3}$')],
        help_text="Format: XXX-001 (ex: 11SS2-001)"
    )
    classroom_enroll_qr = models.CharField(max_length=255, unique=True, null=True, blank=True)
    enrollment_date = models.DateField(default=timezone.now)
    exit_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["classroom", "classroom_enroll_id"],
                name="uq_classroom_enroll_id"
            ),
            models.UniqueConstraint(
                fields=["classroom", "student"],
                condition=Q(status='active'),
                name="uq_active_enrollment_per_classroom"
            ),
            models.CheckConstraint(
                check=Q(exit_date__isnull=True) | Q(exit_date__gte=F("enrollment_date")),
                name="chk_enrollment_dates"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_enrollment_active_not_deleted"
            )
        ]
        indexes = [
            models.Index(fields=["classroom", "status"], name="idx_enrollment_class_active")
        ]

    def clean(self):
        if self.student and self.classroom:
            school_year = self.classroom.school_year_level.school_year_category.school_year
            existing_enrollment = Enrollment.objects.filter(
                student=self.student,
                classroom__school_year_level__school_year_category__school_year=school_year,
                status='active'
            ).exclude(pk=self.pk).exists()
            
            if existing_enrollment:
                raise ValidationError(
                    "L'étudiant est déjà inscrit dans une autre classe cette année"
                )
        
        if self.classroom and self.status == 'active':
            active_count = self.classroom.enrollments.filter(status='active').count()
            if active_count >= self.classroom.capacity:
                raise ValidationError("La salle de classe a atteint sa capacité maximale")

    def __str__(self):
        student_name = self.student.user.get_full_name() if self.student else "No Student"
        return f"{self.classroom_enroll_id} - {student_name}"

class SchoolYearParent(AuditModel):
    school_year = models.ForeignKey("app.SchoolYear", on_delete=models.CASCADE, related_name="parents")
    parent = models.ForeignKey("app.Parent", on_delete=models.CASCADE, related_name="school_years")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school_year", "parent"],
                name="uq_school_year_parent"
            ),
            models.CheckConstraint(
                check=~Q(is_active=True) & Q(is_deleted=True),
                name="chk_school_year_parent_active_not_deleted"
            )
        ]

    def __str__(self):
        return f"{self.parent} ({self.school_year})"

class StudentParent(AuditModel):
    RELATIONSHIP_CHOICES = [
        ('père', 'Père'),
        ('mère', 'Mère'),
        ('tuteur', 'Tuteur'),
        ('tutrice', 'Tutrice'),
        ('grand-parent', 'Grand-parent'),
        ('autre', 'Autre'),
    ]
    
    enrollment = models.ForeignKey("Enrollment", on_delete=models.CASCADE, related_name="student_parents")
    school_year_parent = models.ForeignKey("SchoolYearParent", on_delete=models.CASCADE, related_name="student_links")
    relationship = models.CharField(max_length=20, choices=RELATIONSHIP_CHOICES)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment", "school_year_parent"],
                name="uq_student_parent_relation"
            ),
            models.CheckConstraint(
                check=~Q(is_active=True) & Q(is_deleted=True),
                name="chk_student_parent_active_not_deleted"
            )
        ]

    def clean(self):
        if (self.enrollment.classroom.school_year_level.school_year_category.school_year != 
            self.school_year_parent.school_year):
            raise ValidationError(
                "L'année scolaire de l'inscription et du parent doit correspondre"
            )

    def __str__(self):
        return f"{self.relationship} de {self.enrollment.student} ({self.school_year_parent.school_year})"

