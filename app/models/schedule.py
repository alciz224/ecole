from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db.models import Q, F
from .base import AuditModel

class TimeSlot(AuditModel):
    label = models.CharField(max_length=50)
    start_time = models.TimeField()
    end_time = models.TimeField()
    order_number = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(20)]
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["order_number"],
                name="uq_timeslot_order"
            ),
            models.UniqueConstraint(
                fields=["start_time", "end_time"],
                name="uq_timeslot_times"
            ),
            models.CheckConstraint(
                check=Q(end_time__gt=F("start_time")),
                name="chk_timeslot_duration"
            ),
            models.CheckConstraint(
                check=~Q(label=""),
                name="chk_timeslot_label_not_empty"
            ),
            models.CheckConstraint(
                check=~Q(is_active=True) & Q(is_deleted=True),
                name="chk_timeslot_active_not_deleted"
            )
        ]
        ordering = ["order_number"]

    def __str__(self):
        return f"{self.label} ({self.start_time} - {self.end_time})"

class SchoolYearWeekDay(AuditModel):
    WEEKDAYS = [
        (0, 'Lundi'),
        (1, 'Mardi'),
        (2, 'Mercredi'),
        (3, 'Jeudi'),
        (4, 'Vendredi'),
        (5, 'Samedi'),
        (6, 'Dimanche')
    ]

    school_year = models.ForeignKey("app.SchoolYear", on_delete=models.CASCADE, related_name="week_days")
    weekday = models.PositiveSmallIntegerField(choices=WEEKDAYS)
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school_year", "weekday"],
                name="uq_schoolyear_weekday"
            ),
            models.CheckConstraint(
                check=Q(weekday__gte=0, weekday__lte=6),
                name="chk_valid_weekday"
            ),
            models.CheckConstraint(
                check=~Q(is_active=True) & Q(is_deleted=True),
                name="chk_schyd_active_not_deleted"
            )
        ]
        ordering = ["school_year", "weekday"]

    def __str__(self):
        return f"{self.get_weekday_display()} - {self.school_year}"

class SchoolYearTimetablePeriod(AuditModel):
    school_year = models.ForeignKey("app.SchoolYear", on_delete=models.CASCADE, related_name="timetable_periods")
    label = models.CharField(max_length=50)
    start_date = models.DateField()
    end_date = models.DateField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school_year", "label"],
                name="uq_schoolyear_period_label"
            ),
            models.UniqueConstraint(
                fields=["school_year", "start_date", "end_date"],
                name="uq_schoolyear_period_dates"
            ),
            models.CheckConstraint(
                check=Q(end_date__gte=F("start_date")),
                name="chk_period_dates"
            ),
            models.CheckConstraint(
                check=~Q(label=""),
                name="chk_period_label_not_empty"
            ),
            models.CheckConstraint(
                check=~Q(is_active=True) & Q(is_deleted=True),
                name="chk_schyp_active_not_deleted"
            )
        ]
        ordering = ["school_year", "start_date"]

    def clean(self):
        overlapping = SchoolYearTimetablePeriod.objects.filter(
            school_year=self.school_year,
            start_date__lte=self.end_date,
            end_date__gte=self.start_date
        ).exclude(pk=self.pk).exists()
        
        if overlapping:
            raise ValidationError("Cette période chevauche une période existante")

    def __str__(self):
        return f"{self.label} ({self.start_date} → {self.end_date})"

class TimeTable(AuditModel):
    school_year_timetable_period = models.ForeignKey(
        "app.SchoolYearTimetablePeriod",
        on_delete=models.CASCADE,
        related_name="timetable_slots"
    )
    classroom = models.ForeignKey("app.Classroom", on_delete=models.CASCADE, related_name="timetable")
    course = models.ForeignKey("app.Course", on_delete=models.CASCADE, related_name="timetable")
    weekday = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(6)]
    )
    timeslot = models.ForeignKey("app.TimeSlot", on_delete=models.RESTRICT, related_name="timetable")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school_year_timetable_period", "classroom", "weekday", "timeslot"],
                name="uq_timetable_slot"
            ),
            models.UniqueConstraint(
                fields=["school_year_timetable_period", "course", "weekday", "timeslot"],
                name="uq_timetable_course_slot"
            ),
            models.CheckConstraint(
                check=~Q(is_active=True) & Q(is_deleted=True),
                name="chk_timetable_active_not_deleted"
            )
        ]
        ordering = ["classroom", "weekday", "timeslot__order_number"]

    def clean(self):
        if self.course.classroom != self.classroom:
            raise ValidationError(
                "Le cours doit appartenir à la salle de classe spécifiée"
            )
            
        if (self.course.classroom.school_year_level.school_year_category.school_year != 
            self.school_year_timetable_period.school_year):
            raise ValidationError(
                "L'année scolaire du cours ne correspond pas à la période"
            )

    def __str__(self):
        return f"{self.classroom.name} - {self.course.subject.name} ({self.get_weekday_display()} @ {self.timeslot.label})"

    def get_weekday_display(self):
        return ['Lundi','Mardi','Mercredi','Jeudi','Vendredi','Samedi','Dimanche'][self.weekday]

