from django.db import models

# Create your models here.
from django.db import models
from users.models import CustomUser

class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)
    users = models.ManyToManyField(CustomUser, related_name='skills', blank=True)
    
    def __str__(self):
        return self.name