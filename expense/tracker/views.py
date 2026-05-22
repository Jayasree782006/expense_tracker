from django.shortcuts import render, redirect, get_object_or_404
from .models import Expense
from .forms import ExpenseForm
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from datetime import datetime, timedelta
from .ml_model import predict_category_ml
import csv
from django.http import HttpResponse
from django.contrib.auth import logout

def predict_category(text):
    text = text.lower()

    mapping = {
        "Food": ["pizza", "burger", "food", "restaurant"],
        "Travel": ["uber", "ola", "bus", "train", "taxi"],
        "Shopping": ["amazon", "flipkart", "shop"],
        "Bills": ["electricity", "bill", "recharge"],
        "Entertainment": ["movie", "netflix"],
        "Health": ["hospital", "medicine"],
        "Education": ["course", "book"],
    }

    for category, keywords in mapping.items():
        for word in keywords:
            if word in text:
                return category

    return "Other"

def user_logout(request):
    logout(request)
    return redirect('login')
# ---------- AUTH ---------- #

def user_login(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')

        # 🔥 Empty check
        if not u or not p:
            return render(request, 'login.html', {
                'error': 'All fields are required!'
            })

        user = authenticate(request, username=u, password=p)

        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            return render(request, 'login.html', {
                'error': 'Invalid username or password'
            })

    return render(request, 'login.html')


def register(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')

        # 🔥 Empty check
        if not u or not p:
            return render(request, 'register.html', {
                'error': 'All fields are required!'
            })

        # 🔥 Username exists check
        if User.objects.filter(username=u).exists():
            return render(request, 'register.html', {
                'error': 'Username already exists!'
            })

        User.objects.create_user(username=u, password=p)
        return redirect('login')

    return render(request, 'register.html')


# ---------- DASHBOARD ---------- #


@login_required
def dashboard(request):
    filter_type = request.GET.get('filter')

    expenses = Expense.objects.filter(user=request.user)

    today = datetime.today()

    if filter_type == 'today':
        expenses = expenses.filter(date=today.date())

    elif filter_type == 'week':
        start_week = today - timedelta(days=7)
        expenses = expenses.filter(date__gte=start_week.date())

    elif filter_type == 'month':
        expenses = expenses.filter(date__month=today.month)

    total_income = expenses.filter(type='Income').aggregate(Sum('amount'))['amount__sum'] or 0
    total_expense = expenses.filter(type='Expense').aggregate(Sum('amount'))['amount__sum'] or 0

    balance = total_income - total_expense

    return render(request, 'dashboard.html', {
        'expenses': expenses,
        'total_income': total_income,
        'total_expense': total_expense,
        'balance': balance,
    })
# ---------- ADD ---------- #

@login_required
def add_expense(request):
    form = ExpenseForm(request.POST or None)

    if form.is_valid():
        exp = form.save(commit=False)
        exp.user = request.user

        # 🔥 ML prediction
        exp.category = predict_category_ml(exp.description or "")

        exp.save()
        return redirect('dashboard')

    return render(request, 'add_expense.html', {'form': form})


#----------DOWNLOAD----------#
@login_required
def download_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="expenses.csv"'

    writer = csv.writer(response)
    writer.writerow(['Type', 'Amount', 'Category', 'Description', 'Date'])

    expenses = Expense.objects.filter(user=request.user)

    for exp in expenses:
        writer.writerow([exp.type, exp.amount, exp.category, exp.description, exp.date])

    return response

# ---------- EDIT ---------- #

@login_required
def edit_expense(request, id):
    exp = get_object_or_404(Expense, id=id, user=request.user)

    form = ExpenseForm(request.POST or None, instance=exp)

    if form.is_valid():
        form.save()
        return redirect('dashboard')

    return render(request, 'edit_expense.html', {'form': form})


# ---------- DELETE ---------- #

@login_required
def delete_expense(request, id):
    exp = get_object_or_404(Expense, id=id, user=request.user)

    # 🔥 Prevent deleting income
    if exp.type == "Income":
        return redirect('dashboard')  # or show message

    exp.delete()
    return redirect('dashboard')

# ---------- STATS ---------- #

from django.db.models import Sum
from datetime import datetime

@login_required
def stats(request):
    current_year = datetime.now().year

    data = Expense.objects.filter(
        user=request.user,
        date__year=current_year
    ).values('category').annotate(total=Sum('amount'))

    labels = [x['category'] for x in data]
    values = [float(x['total']) for x in data]  # 🔥 important fix

    return render(request, 'stats.html', {
        'labels': labels,
        'values': values
    })