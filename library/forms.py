from django import forms
from .models import Book, Member, Transaction


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ["title", "author", "isbn", "category", "total_copies", "available_copies", "cover_note"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "author": forms.TextInput(attrs={"class": "form-control"}),
            "isbn": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "total_copies": forms.NumberInput(attrs={"class": "form-control"}),
            "available_copies": forms.NumberInput(attrs={"class": "form-control"}),
            "cover_note": forms.TextInput(attrs={"class": "form-control"}),
        }


class MemberForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ["name", "email", "phone", "address", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "address": forms.TextInput(attrs={"class": "form-control"}),
        }


class IssueBookForm(forms.Form):
    book = forms.ModelChoiceField(
        queryset=Book.objects.filter(available_copies__gt=0),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    member = forms.ModelChoiceField(
        queryset=Member.objects.filter(is_active=True),
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def clean(self):
        cleaned = super().clean()
        book = cleaned.get("book")
        if book and book.available_copies < 1:
            raise forms.ValidationError("No copies of this book are currently available.")
        return cleaned


class ReturnBookForm(forms.Form):
    transaction = forms.ModelChoiceField(
        queryset=Transaction.objects.filter(returned_date__isnull=True),
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Active loan",
    )
