from django.db import models


class UserProfile(models.Model):
    full_name  = models.CharField(max_length=150)
    email      = models.EmailField(unique=True)
    phone      = models.CharField(max_length=20)
    username   = models.CharField(max_length=150, unique=True)
    password   = models.CharField(max_length=255)  # stores hashed password
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username
