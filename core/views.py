from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from .models import News, Comment
from .forms import RegisterForm, NewsForm, CommentForm, CustomPasswordChangeForm


def staff_required(user):
    return user.is_staff


def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация прошла успешно!')
            return redirect('/')
    else:
        form = RegisterForm()
    return render(request, 'core/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('/')
        else:
            messages.error(request, 'Неверное имя пользователя или пароль')
    return render(request, 'core/login.html')

def logout_view(request):
    logout(request)
    return redirect('/')


def index_view(request):
    latest_news = News.objects.all()[:3]  
    return render(request, 'core/index.html', {'latest_news': latest_news})


def contacts_view(request):
    return render(request, 'core/contacts.html')


def news_list_view(request):
    news_list = News.objects.all()
 
    query = request.GET.get('q')
    if query:
        news_list = news_list.filter(Q(title__icontains=query))
  
    sort = request.GET.get('sort')
    if sort == 'old':
        news_list = news_list.order_by('pub_date')
    else:
        news_list = news_list.order_by('-pub_date')
    paginator = Paginator(news_list, 5) 
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'core/news_list.html', {'page_obj': page_obj, 'query': query, 'sort': sort})


def news_detail_view(request, pk):
    news = get_object_or_404(News, pk=pk)
    comments = news.comments.all()
    if request.method == 'POST' and request.user.is_authenticated:
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.news = news
            comment.user = request.user
            comment.save()
            messages.success(request, 'Комментарий добавлен')
            return redirect('news_detail', pk=pk)
    else:
        form = CommentForm()
    return render(request, 'core/news_detail.html', {
        'news': news,
        'comments': comments,
        'form': form,
    })


@login_required
def profile_view(request):
    return render(request, 'core/profile.html', {'user': request.user})


@login_required
def password_change_view(request):
    if request.method == 'POST':
        form = CustomPasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Пароль успешно изменён')
            return redirect('profile')
    else:
        form = CustomPasswordChangeForm(user=request.user)
    return render(request, 'core/password_change.html', {'form': form})


@login_required
def user_comments_view(request):
    comments = Comment.objects.filter(user=request.user).select_related('news')
    return render(request, 'core/profile_comments.html', {'comments': comments})


class NewsCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = News
    form_class = NewsForm
    template_name = 'core/news_form.html'
    success_url = reverse_lazy('core:news_list') 

    def test_func(self):
        return self.request.user.is_staff

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

class NewsUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = News
    form_class = NewsForm
    template_name = 'core/news_form.html'
    success_url = reverse_lazy('news_list')

    def test_func(self):
        return self.request.user.is_staff

class NewsDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = News
    template_name = 'core/news_confirm_delete.html'
    success_url = reverse_lazy('news_list')

    def test_func(self):
        return self.request.user.is_staff