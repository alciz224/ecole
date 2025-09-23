from django.db import models
from django.core.validators import MaxValueValidator
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db.models import Q, F
from app.models import AuditModel, Term, MarkType

class Evaluation(AuditModel):
    SCOPE_CHOICES = [
        ('Académique', 'Académique'),
        ('Interne', 'Interne'),
    ]

    school_year = models.ForeignKey("SchoolYear", on_delete=models.CASCADE, related_name="evaluations")
    scope = models.CharField(max_length=12, choices=SCOPE_CHOICES)
    term = models.ForeignKey(Term, null=True, blank=True, on_delete=models.SET_NULL, related_name="evaluations")
    name = models.CharField(max_length=100, null=True, blank=True)
    school_year_category = models.ForeignKey("SchoolYearCategory", null=True, blank=True, on_delete=models.SET_NULL)
    school_year_level = models.ForeignKey("SchoolYearLevel", null=True, blank=True, on_delete=models.SET_NULL)
    start_date = models.DateField()
    end_date = models.DateField()
    published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['school_year', 'name'],
                condition=Q(scope='Interne'),
                name='uq_internal_evaluation_name'
            ),
            models.UniqueConstraint(
                fields=['school_year', 'term'],
                condition=Q(scope='Académique'),
                name='uq_academic_term_evaluation'
            ),
            models.UniqueConstraint(
                fields=['school_year', 'school_year_category', 'school_year_level'],
                condition=Q(scope='Interne'),
                name='uq_internal_evaluation_session'
            ),
            models.CheckConstraint(
                check=Q(end_date__gte=F('start_date')), 
                name='chk_evaluation_dates'
            ),
        ]

    def clean(self):
        if self.scope == 'Interne':
            if not self.name:
                raise ValidationError({"name": "Le nom est obligatoire pour une évaluation interne."})
            if not self.school_year_category:
                raise ValidationError({
                    "school_year_category": "La catégorie est obligatoire pour une évaluation interne."
                })
            if not self.school_year_level:
                raise ValidationError({
                    "school_year_level": "Le niveau est obligatoire pour une évaluation interne."
                })
        elif self.scope == 'Académique' and not self.term:
            raise ValidationError({
                "term": "Le trimestre est obligatoire pour une évaluation académique."
            })
            
        overlapping = Evaluation.objects.filter(
            school_year=self.school_year,
            start_date__lte=self.end_date,
            end_date__gte=self.start_date
        ).exclude(pk=self.pk)
        
        if overlapping.exists():
            raise ValidationError("La période de cette évaluation chevauche une évaluation existante.")

    def __str__(self):
        return self.name or f"Évaluation - {self.scope} ({self.start_date})"

class EvaluationMarkType(AuditModel):
    evaluation = models.ForeignKey("Evaluation", on_delete=models.CASCADE, related_name="mark_types")
    mark_type = models.ForeignKey("MarkType", on_delete=models.RESTRICT, related_name="evaluation_links")
    coefficiented = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["evaluation", "mark_type"], 
                name="uq_evaluation_mark_type"
            ),
            models.UniqueConstraint(
                fields=["evaluation", "mark_type", "coefficiented"],
                name="uq_evaluation_mark_coefficient"
            )
        ]

    def clean(self):
        if (self.evaluation.scope == 'Académique' and 
            not self.mark_type.is_academic):
            raise ValidationError({
                "mark_type": "Seuls les types de notes académiques sont autorisés pour les évaluations académiques."
            })
            
        if (self.evaluation.scope == 'Interne' and 
            self.mark_type.is_academic):
            raise ValidationError({
                "mark_type": "Les types de notes académiques ne sont pas autorisés pour les évaluations internes."
            })

    def __str__(self):
        return f"{self.mark_type.name} ({self.evaluation})"

class EvaluationSession(AuditModel):
    evaluation = models.ForeignKey("Evaluation", on_delete=models.CASCADE, related_name="sessions")
    evaluation_mark_type = models.ForeignKey("EvaluationMarkType", on_delete=models.CASCADE, related_name="sessions")
    course = models.ForeignKey("Course", on_delete=models.CASCADE, related_name="evaluation_sessions")
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["evaluation_mark_type", "course"],
                name="uq_session_per_course_marktype"
            ),
            models.UniqueConstraint(
                fields=["course", "start_time"],
                name="uq_session_course_start"
            ),
            models.CheckConstraint(
                check=Q(end_time__gt=F('start_time')), 
                name="chk_session_times"
            ),
        ]

    def clean(self):
        if (self.start_time.date() < self.evaluation.start_date or 
            self.end_time.date() > self.evaluation.end_date):
            raise ValidationError(
                "La session doit se dérouler entièrement dans la période de l'évaluation."
            )
            
        if self.course.classroom.school_year_level != self.evaluation.school_year_level:
            raise ValidationError({
                "course": "Le cours doit appartenir au même niveau scolaire que l'évaluation."
            })

    def __str__(self):
        return f"{self.course} - {self.evaluation_mark_type.mark_type.code} ({self.start_time})"

class Mark(AuditModel):
    STATUS_CHOICES = [
        ('Présent', 'Présent'),
        ('Absent', 'Absent'),
        ('Justifié', 'Justifié'),
        ('Dispensé', 'Dispensé'),
    ]
    
    enrollment = models.ForeignKey("Enrollment", on_delete=models.RESTRICT, related_name="marks")
    evaluation_session = models.ForeignKey("EvaluationSession", on_delete=models.CASCADE, related_name="marks")
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Présent')
    comment = models.TextField(null=True, blank=True)
    validated_by = models.ForeignKey(
        "app.CustomUser", null=True, blank=True, on_delete=models.SET_NULL, related_name="validated_marks"
    )
    validated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment", "evaluation_session"],
                name="uq_mark_per_student_session"
            ),
            models.CheckConstraint(
                check=(
                    Q(status='Présent', score__isnull=False) |
                    Q(status__in=['Absent', 'Justifié', 'Dispensé'], score__isnull=True)
                ),
                name="chk_score_presence_by_status"
            ),
            models.CheckConstraint(
                check=(
                    Q(status='Présent', score__gte=0) | 
                    Q(status__in=['Absent', 'Justifié', 'Dispensé'])
                ),
                name="chk_score_non_negative"
            ),
            models.CheckConstraint(
                check=(
                    Q(validated_by__isnull=True, validated_at__isnull=True) |
                    Q(validated_by__isnull=False, validated_at__isnull=False)
                ),
                name="chk_validation_timestamp"
            )
        ]

    def clean(self):
        if self.enrollment.status != 'active':
            raise ValidationError(
                "Les notes ne peuvent être attribuées qu'aux étudiants actifs."
            )
            
        if self.status == 'Présent' and self.score is not None:
            try:
                max_score = self.enrollment.classroom.school_year_level.max_score
            except SchoolYearLevel.DoesNotExist:
                raise ValidationError("Niveau scolaire associé introuvable")
                
            if self.score > max_score:
                raise ValidationError({
                    "score": f"Le score ne peut pas dépasser {max_score} (maximum du niveau)"
                })
        
        if self.status == 'Présent' and self.score is None:
            raise ValidationError({
                "score": "Un score est requis pour les étudiants présents"
            })
        
        if (self.validated_by and 
            self.validated_by.current_role not in ["teacher", "admin"]):
            raise ValidationError({
                "validated_by": "Seuls les enseignants ou administrateurs peuvent valider les notes"
            })
            
        if not self.evaluation_session.course.classroom.enrollments.filter(
            pk=self.enrollment.pk).exists():
            raise ValidationError({
                "enrollment": "L'étudiant n'est pas inscrit dans ce cours"
            })

    def save(self, *args, **kwargs):
        if self.validated_by and not self.validated_at:
            self.validated_at = timezone.now()
        elif not self.validated_by:
            self.validated_at = None
            
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.enrollment} - {self.evaluation_session} : {self.score}"

