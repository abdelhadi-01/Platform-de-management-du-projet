from django.test import TestCase

# Create your tests here.
from django.test import TestCase
from django.urls import reverse
from .models import CustomUser

class UserTestCase(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username='testuser',
            password='testpass123',
            email='test@example.com',
            role='COLLABORATOR',
            weekly_availability=40
        )
        
        self.admin = CustomUser.objects.create_superuser(
            username='admin',
            password='adminpass123',
            email='admin@example.com'
        )
    
    def test_user_creation(self):
        self.assertEqual(self.user.username, 'testuser')
        self.assertEqual(self.user.role, 'COLLABORATOR')
        self.assertEqual(self.user.weekly_availability, 40)
        self.assertFalse(self.user.is_staff)
    
    def test_admin_creation(self):
        self.assertEqual(self.admin.username, 'admin')
        self.assertTrue(self.admin.is_staff)
        self.assertTrue(self.admin.is_superuser)
    
    def test_login_view(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users/login.html')
        
        response = self.client.post(reverse('login'), {
            'username': 'testuser',
            'password': 'testpass123'
        })
        self.assertRedirects(response, reverse('home'))
    
    def test_register_view(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users/register.html')
        
        response = self.client.post(reverse('register'), {
            'username': 'newuser',
            'email': 'new@example.com',
            'password1': 'complexpass123',
            'password2': 'complexpass123',
            'weekly_availability': 35
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(CustomUser.objects.filter(username='newuser').exists())