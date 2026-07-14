from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Book, Member, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "book_count")
    search_fields = ("name",)

    def book_count(self, obj):
        return obj.books.count()
    book_count.short_description = "Books"


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        "title", "author", "isbn", "category",
        "total_copies", "available_copies", "availability_badge",
    )
    list_filter = ("category",)
    search_fields = ("title", "author", "isbn")
    list_editable = ("total_copies",)

    def availability_badge(self, obj):
        color = "#2e7d32" if obj.is_available else "#c62828"
        label = f"{obj.available_copies} available" if obj.is_available else "All issued"
        return format_html(
            '<span style="padding:2px 8px;border-radius:10px;background:{};color:white;font-size:11px;">{}</span>',
            color, label,
        )
    availability_badge.short_description = "Status"


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "is_active", "active_loans_count", "outstanding_fine")
    list_filter = ("is_active",)
    search_fields = ("name", "email", "phone")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "id", "book", "member", "issue_date", "due_date",
        "returned_date", "overdue_badge", "fine_amount", "fine_paid",
    )
    list_filter = ("fine_paid", "issue_date")
    search_fields = ("book__title", "member__name")
    autocomplete_fields = ("book", "member")
    actions = ["mark_returned_action", "mark_fine_paid"]

    def overdue_badge(self, obj):
        if obj.is_returned:
            return format_html('<span style="color:#2e7d32;">Returned</span>')
        if obj.is_overdue:
            return format_html(
                '<span style="color:#c62828;font-weight:bold;">Overdue ({} days)</span>',
                obj.days_overdue,
            )
        return format_html('<span style="color:#1565c0;">On loan</span>')
    overdue_badge.short_description = "Status"

    @admin.action(description="Mark selected as returned (auto fine calc)")
    def mark_returned_action(self, request, queryset):
        count = 0
        for txn in queryset.filter(returned_date__isnull=True):
            txn.mark_returned()
            count += 1
        self.message_user(request, f"{count} transaction(s) marked as returned.")

    @admin.action(description="Mark fine as paid")
    def mark_fine_paid(self, request, queryset):
        updated = queryset.update(fine_paid=True)
        self.message_user(request, f"{updated} transaction(s) marked fine paid.")


# Customize admin site header/title for a nicer dashboard feel
admin.site.site_header = "Library Management System"
admin.site.site_title = "Library Admin"
admin.site.index_title = "Administration Dashboard"
