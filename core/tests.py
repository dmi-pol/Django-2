import pytest
from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse
from core.models import News, Comment
from django.core.files.uploadedfile import SimpleUploadedFile
from datetime import datetime


@pytest.mark.django_db
def test_news_creation():
    user = User.objects.create_user(username='testuser', password='12345')
    news = News.objects.create(
        title='Заголовок',
        content='Текст новости',
        author=user
    )
    assert news.title == 'Заголовок'
    assert str(news) == 'Заголовок'

@pytest.mark.django_db
def test_comment_creation():
    user = User.objects.create_user(username='commenter')
    news = News.objects.create(title='Новость', content='...', author=user)
    comment = Comment.objects.create(news=news, user=user, text='Супер!')
    assert comment.text == 'Супер!'
    assert comment.news.title == 'Новость'


@pytest.mark.django_db
def test_index_view():
    client = Client()
    response = client.get(reverse('core:index'))
    assert response.status_code == 200
    assert 'latest_news' in response.context

@pytest.mark.django_db
def test_register_user():
    client = Client()
    response = client.post(reverse('core:register'), {
        'username': 'newuser',
        'email': 'new@example.com',
        'password1': 'ComplexPass123',
        'password2': 'ComplexPass123',
    })
    assert response.status_code == 302  
    assert User.objects.filter(username='newuser').exists()

@pytest.mark.django_db
def test_news_list_search():
    user = User.objects.create_user(username='author')
    News.objects.create(title='Python новости', content='...', author=user)
    News.objects.create(title='Django уроки', content='...', author=user)
    client = Client()
    response = client.get(reverse('core:news_list'), {'q': 'Python'})
    assert response.status_code == 200
    assert len(response.context['page_obj']) == 1
    assert 'Python новости' in response.context['page_obj'][0].title

@pytest.mark.django_db
def test_comment_requires_login():
    user = User.objects.create_user(username='user')
    news = News.objects.create(title='Новость', content='...', author=user)
    client = Client()
    response = client.post(reverse('core:news_detail', args=[news.pk]), {
        'text': 'Анонимный комментарий'
    })
    assert response.status_code == 302
    assert '/login/' in response.url

@pytest.mark.django_db
def test_staff_can_create_news():
    staff_user = User.objects.create_user(username='staff', password='staff', is_staff=True)
    client = Client()
    client.login(username='staff', password='staff')
    response = client.post(reverse('core:news_create'), {
        'title': 'Новость от персонала',
        'content': 'Содержание',
    })
    assert response.status_code == 302
    assert News.objects.filter(title='Новость от персонала').exists()