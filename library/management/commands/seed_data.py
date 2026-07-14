from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from library.models import Book, Category, Member, Transaction


class Command(BaseCommand):
    help = "Populate the database with demo library data."

    def handle(self, *args, **options):
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@example.com", "admin123")
            self.stdout.write(self.style.SUCCESS("Created superuser: admin / admin123"))

        categories = {}
        for name in ["Fiction", "Science", "Technology", "History", "Biography"]:
            categories[name], _ = Category.objects.get_or_create(name=name)

        books_data = [
            ("The Pragmatic Programmer", "Andrew Hunt", "9780135957059", "Technology", 3),
            ("Clean Code", "Robert C. Martin", "9780132350884", "Technology", 2),
            ("Sapiens", "Yuval Noah Harari", "9780062316097", "History", 4),
            ("A Brief History of Time", "Stephen Hawking", "9780553380163", "Science", 2),
            ("The Alchemist", "Paulo Coelho", "9780061122415", "Fiction", 5),
            ("Steve Jobs", "Walter Isaacson", "9781451648539", "Biography", 2),
            ("Atomic Habits", "James Clear", "9780735211292", "Science", 3),
            ("1984", "George Orwell", "9780451524935", "Fiction", 4),
        ]
        books = []
        for title, author, isbn, cat, copies in books_data:
            book, _ = Book.objects.get_or_create(
                isbn=isbn,
                defaults=dict(
                    title=title, author=author, category=categories[cat],
                    total_copies=copies, available_copies=copies,
                ),
            )
            books.append(book)

        members_data = [
            ("Aditya Sharma", "aditya.sharma@example.com", "+919876543210"),
            ("Priya Nair", "priya.nair@example.com", "+919876543211"),
            ("Rahul Verma", "rahul.verma@example.com", "+919876543212"),
            ("Sneha Iyer", "sneha.iyer@example.com", "+919876543213"),
        ]
        members = []
        for name, email, phone in members_data:
            member, _ = Member.objects.get_or_create(email=email, defaults=dict(name=name, phone=phone))
            members.append(member)

        # A few sample transactions: one overdue, one active, one returned
        if not Transaction.objects.exists():
            t1 = Transaction.objects.create(
                book=books[0], member=members[0], issue_date=date.today() - timedelta(days=20)
            )
            books[0].available_copies -= 1
            books[0].save()

            t2 = Transaction.objects.create(
                book=books[2], member=members[1], issue_date=date.today() - timedelta(days=3)
            )
            books[2].available_copies -= 1
            books[2].save()

            t3 = Transaction.objects.create(
                book=books[4], member=members[2], issue_date=date.today() - timedelta(days=10)
            )
            books[4].available_copies -= 1
            books[4].save()
            t3.mark_returned(return_date=date.today() - timedelta(days=1))

            self.stdout.write(self.style.SUCCESS("Seeded sample transactions."))

        self.stdout.write(self.style.SUCCESS(f"Seeded {len(books)} books and {len(members)} members."))
