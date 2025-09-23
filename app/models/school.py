from django.db import models
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils.translation import gettext_lazy as _
from app.models import AcademicYear, Category, CategoryLevel, CategoryTrack, Subject, CustomUser, Teacher, Region, Prefecture, SousPrefecture, Quartier, AuditModel
import string


class School(AuditModel):
    SCHOOL_TYPES = [
        ('public', 'Public'),
        ('private', 'Privé'),
        ('religious', 'Confessionnel')
    ]
    school_type = models.CharField(max_length=20, choices=SCHOOL_TYPES, default='public')
    school_name = models.CharField(max_length=200)
    region = models.ForeignKey("app.Region", on_delete=models.RESTRICT, related_name="schools")
    prefecture = models.ForeignKey("app.Prefecture", on_delete=models.RESTRICT, related_name="schools")
    sous_prefecture = models.ForeignKey("app.SousPrefecture", on_delete=models.RESTRICT, related_name="schools")
    quartier = models.ForeignKey("app.Quartier", on_delete=models.RESTRICT, related_name="schools")
    address = models.TextField()
    phone_number = models.CharField(
        max_length=20,
        validators=[RegexValidator(r'^[+]?[0-9\s-]{8,20}$')],
        null=True, blank=True
    )
    email = models.EmailField(null=True, blank=True)
    logo = models.ImageField(upload_to="images/school", blank=True, null=True)
    website = models.URLField(max_length=255, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school_name", "region", "prefecture", "sous_prefecture", "quartier"],
                name="uq_school_name_rpsq"
            ),
            models.CheckConstraint(
                check=~Q(school_name=""),
                name="chk_school_name_not_empty"
            ),
            models.CheckConstraint(
                check=~(Q(is_active=True) & Q(is_deleted=True)),
                name="chk_school_active_not_deleted"
            ),
        ]
    
    def __str__(self):
        return self.school_name





class SchoolYear(AuditModel):
    school = models.ForeignKey("app.School", on_delete=models.CASCADE, related_name="years")
    academic_year = models.ForeignKey("app.AcademicYear", on_delete=models.RESTRICT, related_name="school_years")
    is_current = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "academic_year"],
                name="uq_school_year_school_academic"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_school_year_active_not_deleted"
            ),
            models.CheckConstraint(
                check=(
                    Q(is_current=True) | 
                    Q(is_current=False)
                ),
                name="chk_current_flag"
            )
        ]
        indexes = [
            models.Index(fields=["school", "is_current"], name="idx_school_year_current")
        ]

    def clean(self):
        if self.is_current:
            current_exists = SchoolYear.objects.filter(
                school=self.school, 
                is_current=True
            ).exclude(pk=self.pk).exists()
            
            if current_exists:
                raise ValidationError(
                    "Une seule année scolaire peut être courante par établissement"
                )

    def __str__(self):
        return f"{self.school} - {self.academic_year}"

class SchoolYearCategory(AuditModel):
    school_year = models.ForeignKey("app.SchoolYear", on_delete=models.CASCADE, related_name="categories")
    category = models.ForeignKey("app.Category", on_delete=models.RESTRICT, related_name="school_year_categories")
    head_of_category = models.ForeignKey(
        "app.CustomUser",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="headed_categories"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school_year", "category"],
                name="uq_school_year_category"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_school_year_category_active_not_deleted"
            )
        ]

    def __str__(self):
        return f"{self.category.name} ({self.school_year})"


class SchoolYearLevel(AuditModel):
    school_year_category = models.ForeignKey(
        "app.SchoolYearCategory",
        on_delete=models.CASCADE,
        related_name="levels"
    )
    category_level = models.ForeignKey(
        "app.CategoryLevel",
        on_delete=models.RESTRICT,
        related_name="school_year_levels"
    )
    is_exam_level = models.BooleanField(default=False)
    max_score = models.DecimalField(max_digits=5, decimal_places=2, default=20.00)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school_year_category", "category_level"],
                name="uq_school_year_level"
            ),
            models.CheckConstraint(
                check=Q(max_score__gt=0, max_score__lte=100),
                name="chk_school_year_level_max_score"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_school_year_level_active_not_deleted"
            ),
        ]

    def clean(self):
        base_category = self.school_year_category.category
        if self.category_level.category_id != base_category.id:
            raise ValidationError({
                "category_level": _("Ce niveau n'appartient pas à la catégorie choisie.")
            })
        return super().clean()

    def __str__(self):
        return f"{self.category_level.name} ({self.school_year_category})"



class SchoolYearTrack(AuditModel):
    school_year_category = models.ForeignKey(
        "app.SchoolYearCategory",
        on_delete=models.CASCADE,
        related_name="tracks"
    )
    category_track = models.ForeignKey(
        "app.CategoryTrack",
        on_delete=models.RESTRICT,
        related_name="school_year_tracks"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school_year_category", "category_track"],
                name="uq_school_year_track"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_school_year_track_active_not_deleted"
            ),
        ]

    def clean(self):
        # Validité de la relation entre track et sa catégorie
        base_category = self.school_year_category.category

        if not base_category.has_tracks:
            raise ValidationError({
                "category_track": "Cette catégorie ne permet pas d’options (tracks)."
            })

        if self.category_track.category_id != base_category.id:
            raise ValidationError({
                "category_track": "L’option (track) ne correspond pas à la catégorie liée à cette année scolaire."
            })

        return super().clean()

    def __str__(self):
        return f"{self.category_track.code} ({self.school_year_category})"



class Classroom(AuditModel):
    school_year_level = models.ForeignKey(
        "app.SchoolYearLevel",
        on_delete=models.CASCADE,
        related_name="classrooms"
    )
    school_year_track = models.ForeignKey(
        "app.SchoolYearTrack",
        on_delete=models.CASCADE,
        related_name="classrooms",
        null=True,
        blank=True
    )
    name = models.CharField(max_length=50, editable=False)
    capacity = models.PositiveIntegerField(default=40)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school_year_level", "name"],
                condition=Q(school_year_track__isnull=True),
                name="uq_classroom_level_name_if_no_track"
            ),
            models.UniqueConstraint(
                fields=["school_year_level", "school_year_track", "name"],
                condition=Q(school_year_track__isnull=False),
                name="uq_classroom_level_track_name_if_has_track"
            ),
            models.CheckConstraint(
                check=Q(capacity__gt=0),
                name="chk_classroom_capacity_positive"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_classroom_active_not_deleted"
            ),
        ]

    def clean(self):
        super().clean()

        # Vérifier intégrité entre level et track
        level_category = self.school_year_level.school_year_category.category

        if self.school_year_track:
            track_category = self.school_year_track.school_year_category.category

            if level_category.id != track_category.id:
                raise ValidationError({
                    "school_year_track": _(
                        "L’option sélectionnée ne correspond pas à la catégorie du niveau."
                    )
                })

        # Vérifier unicité de name dans le groupe (sauvegarde défensive)
        qs = Classroom.objects.exclude(pk=self.pk)
        if self.school_year_track is None:
            conflict = qs.filter(
                school_year_level=self.school_year_level,
                school_year_track__isnull=True,
                name=self.name
            )
            if conflict.exists():
                raise ValidationError({
                    'name': _("Une classe avec ce nom et niveau existe déjà sans option.")
                })
        else:
            conflict = qs.filter(
                school_year_level=self.school_year_level,
                school_year_track=self.school_year_track,
                name=self.name
            )
            if conflict.exists():
                raise ValidationError({
                    'name': _("Une classe avec ce nom, niveau et option existe déjà.")
                })

    def save(self, *args, **kwargs):
        level_name = self.school_year_level.category_level.name.strip()
        level_order = self.school_year_level.category_level.order_number
        track_name = self.school_year_track.category_track.name.strip() if self.school_year_track else None
        
        
        annee = " " if level_order == 13 else " Année "

        if self.school_year_track:
            base_name = f"{level_name}{annee}{track_name}"
            group_filter = {
                "school_year_level": self.school_year_level,
                "school_year_track": self.school_year_track
            }
        else:
            base_name = f"{level_name}{annee}"
            group_filter = {
                "school_year_level": self.school_year_level,
                "school_year_track__isnull": True
            }

        existing = Classroom.objects.filter(**group_filter).exclude(pk=self.pk)
        suffix_index = existing.count()

        if suffix_index >= 26:
            raise ValidationError(_("Nombre maximum de classes par groupe (A-Z) dépassé."))

        suffix_letter = string.ascii_uppercase[suffix_index]
        self.name = f"{base_name} {suffix_letter}"

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class SchoolYearTeacher(AuditModel):
    teacher = models.ForeignKey(
        "app.Teacher",
        on_delete=models.CASCADE,
        related_name="school_year_teachers"
    )
    school_year = models.ForeignKey(
        "app.SchoolYear",
        on_delete=models.CASCADE,
        related_name="school_year_teachers"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["teacher", "school_year"],
                name="uq_teacher_school_year"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_syt_active_not_deleted"
            )
        ]

    def __str__(self):
        return f"{self.teacher} - {self.school_year.school.school_name} ({self.school_year.academic_year.name})"


class Course(AuditModel):
    classroom = models.ForeignKey(
        "app.Classroom",
        on_delete=models.CASCADE,
        related_name="courses"
    )
    subject = models.ForeignKey(
        "app.Subject",
        on_delete=models.RESTRICT,
        related_name="courses"
    )
    school_year_teacher = models.ForeignKey(
        "app.SchoolYearTeacher",
        on_delete=models.RESTRICT,
        related_name="courses",
        null=True,
        blank=True
    )
    coefficient = models.PositiveSmallIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["classroom", "subject"],
                name="uq_course_classroom_subject"
            ),
            models.UniqueConstraint(
                fields=["classroom", "subject", "school_year_teacher"],
                name="uq_course_subject_teacher"
            ),
            models.CheckConstraint(
                check=Q(coefficient__gte=1),
                name="chk_course_coefficient_positive"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_course_active_not_deleted"
            )
        ]

    def clean(self):
        super().clean()

        if self.school_year_teacher:
            course_school_year = (
                self.classroom
                .school_year_level
                .school_year_category
                .school_year
            )

            if self.school_year_teacher.school_year != course_school_year:
                raise ValidationError({
                    "school_year_teacher": _(
                        "L'enseignant n'est pas affecté à cette année scolaire."
                    )
                })

            if self.school_year_teacher.school_year.school != course_school_year.school:
                raise ValidationError({
                    "school_year_teacher": _(
                        "L'enseignant n'appartient pas à cet établissement pour cette année scolaire."
                    )
                })

    def __str__(self):
        return f"{self.subject.name} ({self.classroom.name})"



