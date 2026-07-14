from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import BookForm, IssueBookForm, MemberForm, ReturnBookForm
from .models import Book, Member, Transaction


def is_staff_user(user):
    return user.is_staff


# ---------------------------------------------------------------------------
# Public / general views
# ---------------------------------------------------------------------------
def home(request):
    context = {
        "total_books": Book.objects.count(),
        "total_members": Member.objects.count(),
        "books_on_loan": Transaction.objects.filter(returned_date__isnull=True).count(),
        "overdue_count": sum(1 for t in Transaction.objects.filter(returned_date__isnull=True) if t.is_overdue),
    }
    return render(request, "library/home.html", context)


class BookListView(ListView):
    model = Book
    template_name = "library/book_list.html"
    context_object_name = "books"
    paginate_by = 12

    def get_queryset(self):
        qs = Book.objects.select_related("category").all()
        q = self.request.GET.get("q")
        if q:
            qs = qs.filter(
                Q(title__icontains=q) | Q(author__icontains=q) | Q(isbn__icontains=q)
            )
        return qs


class BookDetailView(DetailView):
    model = Book
    template_name = "library/book_detail.html"
    context_object_name = "book"


class MemberListView(ListView):
    model = Member
    template_name = "library/member_list.html"
    context_object_name = "members"
    paginate_by = 12


class MemberDetailView(DetailView):
    model = Member
    template_name = "library/member_detail.html"
    context_object_name = "member"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["transactions"] = self.object.transactions.select_related("book").all()
        return ctx


# ---------------------------------------------------------------------------
# CRUD (staff only) for Book / Member
# ---------------------------------------------------------------------------
class BookCreateView(CreateView):
    model = Book
    form_class = BookForm
    template_name = "library/book_form.html"
    success_url = reverse_lazy("library:book_list")


class BookUpdateView(UpdateView):
    model = Book
    form_class = BookForm
    template_name = "library/book_form.html"
    success_url = reverse_lazy("library:book_list")


class BookDeleteView(DeleteView):
    model = Book
    template_name = "library/confirm_delete.html"
    success_url = reverse_lazy("library:book_list")


class MemberCreateView(CreateView):
    model = Member
    form_class = MemberForm
    template_name = "library/member_form.html"
    success_url = reverse_lazy("library:member_list")


class MemberUpdateView(UpdateView):
    model = Member
    form_class = MemberForm
    template_name = "library/member_form.html"
    success_url = reverse_lazy("library:member_list")


class MemberDeleteView(DeleteView):
    model = Member
    template_name = "library/confirm_delete.html"
    success_url = reverse_lazy("library:member_list")


# ---------------------------------------------------------------------------
# Issue / Return
# ---------------------------------------------------------------------------
def issue_book(request):
    if request.method == "POST":
        form = IssueBookForm(request.POST)
        if form.is_valid():
            book = form.cleaned_data["book"]
            member = form.cleaned_data["member"]
            Transaction.objects.create(book=book, member=member, issue_date=date.today())
            book.available_copies -= 1
            book.save()
            messages.success(request, f'"{book.title}" issued to {member.name}.')
            return redirect("library:transaction_list")
    else:
        form = IssueBookForm()
    return render(request, "library/issue_book.html", {"form": form})


def return_book(request):
    if request.method == "POST":
        form = ReturnBookForm(request.POST)
        if form.is_valid():
            txn = form.cleaned_data["transaction"]
            fine = txn.mark_returned()
            if fine:
                messages.warning(request, f'Book returned. Fine of ₹{fine} applies for {txn.days_overdue} overdue day(s).')
            else:
                messages.success(request, "Book returned on time. No fine.")
            return redirect("library:transaction_list")
    else:
        form = ReturnBookForm()
    return render(request, "library/return_book.html", {"form": form})


def return_book_direct(request, pk):
    """Return a specific transaction directly from a list (button)."""
    txn = get_object_or_404(Transaction, pk=pk, returned_date__isnull=True)
    fine = txn.mark_returned()
    if fine:
        messages.warning(request, f'Returned "{txn.book.title}". Fine of ₹{fine} applies.')
    else:
        messages.success(request, f'Returned "{txn.book.title}". No fine.')
    return redirect("library:transaction_list")


class TransactionListView(ListView):
    model = Transaction
    template_name = "library/transaction_list.html"
    context_object_name = "transactions"
    paginate_by = 15

    def get_queryset(self):
        qs = Transaction.objects.select_related("book", "member").all()
        status = self.request.GET.get("status")
        if status == "active":
            qs = qs.filter(returned_date__isnull=True)
        elif status == "returned":
            qs = qs.filter(returned_date__isnull=False)
        elif status == "overdue":
            qs = [t for t in qs.filter(returned_date__isnull=True) if t.is_overdue]
        return qs


# ---------------------------------------------------------------------------
# Dashboard (staff)
# ---------------------------------------------------------------------------
@login_required
@user_passes_test(is_staff_user)
def dashboard(request):
    active_loans = Transaction.objects.filter(returned_date__isnull=True)
    overdue = [t for t in active_loans if t.is_overdue]
    total_fines_collected = Transaction.objects.filter(fine_paid=True).aggregate(s=Sum("fine_amount"))["s"] or 0
    total_fines_pending = Transaction.objects.filter(fine_paid=False, fine_amount__gt=0).aggregate(s=Sum("fine_amount"))["s"] or 0

    top_books = (
        Transaction.objects.values("book__title")
        .annotate(times_issued=Count("id"))
        .order_by("-times_issued")[:5]
    )

    context = {
        "total_books": Book.objects.count(),
        "total_copies": Book.objects.aggregate(s=Sum("total_copies"))["s"] or 0,
        "total_members": Member.objects.count(),
        "active_members": Member.objects.filter(is_active=True).count(),
        "active_loans_count": active_loans.count(),
        "overdue_count": len(overdue),
        "overdue_loans": overdue,
        "total_fines_collected": total_fines_collected,
        "total_fines_pending": total_fines_pending,
        "top_books": top_books,
        "recent_transactions": Transaction.objects.select_related("book", "member").order_by("-issue_date")[:8],
    }
    return render(request, "library/dashboard.html", context)
