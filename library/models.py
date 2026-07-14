from datetime import date, timedelta

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from django.urls import reverse


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
LOAN_PERIOD_DAYS = 14          # days a book can be kept before it's overdue
FINE_PER_DAY = 5                # currency units charged per day overdue
MAX_FINE_CAP = 500              # optional cap on total fine per transaction


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    isbn = models.CharField("ISBN", max_length=13, unique=True)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="books"
    )
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)
    added_on = models.DateTimeField(auto_now_add=True)
    cover_note = models.CharField(max_length=255, blank=True, help_text="Shelf location / notes")

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} ({self.author})"

    def get_absolute_url(self):
        return reverse("library:book_detail", args=[self.pk])

    @property
    def is_available(self):
        return self.available_copies > 0

    @property
    def copies_issued(self):
        return self.total_copies - self.available_copies


class Member(models.Model):
    phone_regex = RegexValidator(
        regex=r"^\+?\d{7,15}$", message="Enter a valid phone number."
    )

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, null=True, blank=True, related_name="member_profile"
    )
    name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone = models.CharField(validators=[phone_regex], max_length=17, blank=True)
    address = models.CharField(max_length=255, blank=True)
    membership_date = models.DateField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def outstanding_fine(self):
        agg = self.transactions.filter(fine_paid=False).aggregate(models.Sum("fine_amount"))
        return agg["fine_amount__sum"] or 0

    @property
    def active_loans_count(self):
        return self.transactions.filter(returned_date__isnull=True).count()


class Transaction(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="transactions")
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="transactions")
    issue_date = models.DateField(default=date.today)
    due_date = models.DateField(blank=True, null=True)
    returned_date = models.DateField(blank=True, null=True)
    fine_amount = models.PositiveIntegerField(default=0)
    fine_paid = models.BooleanField(default=False)
    issued_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="issued_transactions"
    )

    class Meta:
        ordering = ["-issue_date"]

    def __str__(self):
        status = "Returned" if self.returned_date else "Issued"
        return f"{self.book.title} -> {self.member.name} [{status}]"

    def save(self, *args, **kwargs):
        if not self.due_date:
            self.due_date = self.issue_date + timedelta(days=LOAN_PERIOD_DAYS)
        super().save(*args, **kwargs)

    @property
    def is_returned(self):
        return self.returned_date is not None

    @property
    def is_overdue(self):
        if self.is_returned:
            return False
        return date.today() > self.due_date

    @property
    def days_overdue(self):
        end = self.returned_date or date.today()
        delta = (end - self.due_date).days
        return max(delta, 0)

    def calculate_fine(self):
        """Compute fine based on days overdue, capped at MAX_FINE_CAP."""
        fine = self.days_overdue * FINE_PER_DAY
        return min(fine, MAX_FINE_CAP)

    def mark_returned(self, return_date=None):
        """Return the book, update copy counts and fine."""
        self.returned_date = return_date or date.today()
        self.fine_amount = self.calculate_fine()
        self.save()
        self.book.available_copies += 1
        self.book.save()
        return self.fine_amount
