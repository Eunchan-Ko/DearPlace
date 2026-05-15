from django.db import models
from django.conf import settings
# Create your models here.
class Place(models.Model):
    
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50, blank=True)
    address = models.CharField(max_length=255)

    lattitude = models.DecimalField(max_digits=12, decimal_places=8, null=True)
    longtitude = models.DecimalField(max_digits=12, decimal_places=8, null=True)

    t_place_url = models.URLField(blank=True)
    rating_avg = models.FloatField(default=0.0)

    def __str__(self):
        return self.name