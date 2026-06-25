from rest_framework import serializers
from .models import Place, Theme, Heart

class PlaceSerializer(serializers.ModelSerializer):
    latitude = serializers.ReadOnlyField()
    longitude = serializers.ReadOnlyField()

    class Meta:
        model = Place
        # embedding(벡터)은 응답에 내보내지 않는다(용량·DRF 직렬화 이슈 방지)
        exclude = ['embedding']


class ThemeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Theme
        fields = '__all__'


class HeartSerializer(serializers.ModelSerializer):
    place = PlaceSerializer(read_only=True)

    class Meta:
        model = Heart
        fields = '__all__'