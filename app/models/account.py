from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import RegexValidator, MaxValueValidator
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db.models import Q, F
from app.models import AuditModel

class CustomUserManager(BaseUserManager):
    def create_user(self, username, email, password=None, **extra_fields):
        if not username:
            raise ValueError("Le nom d'utilisateur est obligatoire")
        if not email:
            raise ValueError("L'adresse e-mail est obligatoire")
        email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(username, email, password, **extra_fields)

class CustomUser(AbstractUser):
    email = models.EmailField(unique=True)
    last_password_change = models.DateTimeField(default=timezone.now)
    failed_login_attempts = models.PositiveSmallIntegerField(
        default=0,
        validators=[MaxValueValidator(10)]
    )
    profile_picture = models.CharField(max_length=255, null=True, blank=True)
    is_deleted = models.BooleanField(default=False)
    
    objects = CustomUserManager()
    REQUIRED_FIELDS = ['email']
    
    class Meta:
        constraints = [
            models.CheckConstraint(
                check=~Q(username=""),
                name="chk_username_not_empty"
            ),
            models.CheckConstraint(
                check=~Q(email=""),
                name="chk_email_not_empty"
            ),
        ]
        indexes = [
            models.Index(fields=["username"], name="idx_user_username"),
            models.Index(fields=["email"], name="idx_user_email"),
        ]

    def clean(self):
        if self.email and "@" not in self.email:
            raise ValidationError({"email": "Adresse email invalide"})
            
    def __str__(self):
        return self.username



class Teacher(AuditModel):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name="teacher_profile")
    employee_number = models.CharField(
        max_length=20,
        unique=True,
        validators=[RegexValidator(r'^[A-Z0-9]{5,20}$')]
    )
    hire_date = models.DateField(default=timezone.now)
    photo = models.CharField(max_length=255, null=True, blank=True)
    teacher_profile_qr = models.CharField(max_length=255, unique=True, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee_number"],
                name="uq_teacher_employee_number"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_teacher_active_not_deleted"
            )
        ]

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.employee_number}"

class Student(AuditModel):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name="student_profile")
    enrollment_number = models.CharField(
        max_length=20,
        unique=True,
        validators=[RegexValidator(r'^[A-Z0-9]{5,20}$')]
    )
    date_of_birth = models.DateField()
    gender = models.CharField(
        max_length=10,
        choices=[('M', 'Masculin'), ('F', 'Féminin'), ('Other', 'Autre')]
    )
    photo = models.CharField(max_length=255, null=True, blank=True)
    student_profile_qr = models.CharField(max_length=255, unique=True, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment_number"],
                name="uq_student_enrollment_number"
            ),
            models.CheckConstraint(
                check=Q(date_of_birth__lte=timezone.now().date()),
                name="chk_valid_birthdate"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_student_active_not_deleted"
            )
        ]

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.enrollment_number}"

class Parent(AuditModel):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name="parent_profile")
    phone_number = models.CharField(
        max_length=20,
        validators=[RegexValidator(r'^[+]?[0-9\s-]{8,20}$')]
    )
    address = models.TextField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=~Q(phone_number=""),
                name="chk_parent_phone_not_empty"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_parent_active_not_deleted"
            )
        ]


    def __str__(self):
        return self.user.get_full_name()

class Admin(AuditModel):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name="admin_profile")

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_admin_active_not_deleted"
            )
        ]

    def __str__(self):
        return self.user.get_full_name()

class SchoolAdmin(AuditModel):
    
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="school_admin_profiles")
    school = models.ForeignKey('School', on_delete=models.CASCADE, related_name="school_admins")
    school_year = models.ForeignKey('SchoolYear', on_delete=models.CASCADE, related_name="school_admins")
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "user", "school_year"],
                name="uq_school_admin_assignment"
            ),
            models.CheckConstraint(
                check=Q(is_active=False) | Q(is_deleted=False),
                name="chk_school_admin_active_not_deleted"
            )
        ]

    def clean(self):
            
        if self.school_year.school != self.school:
            raise ValidationError(
                "L'année scolaire doit appartenir à l'établissement"
            )

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.school.school_name} ({self.school_year})"

