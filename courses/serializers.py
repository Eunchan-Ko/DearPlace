from rest_framework import serializers
from .models import Course, CourseDetail, Review
from places.serializers import PlaceSerializer

class CourseDetailSerializer(serializers.ModelSerializer):
    place = PlaceSerializer(read_only=True)

    class Meta:
        model = CourseDetail
        fields = '__all__'


class ReviewSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Review
        fields = '__all__'


class CourseSerializer(serializers.ModelSerializer):
    details = CourseDetailSerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True)
    creator_username = serializers.CharField(source='creator.username', read_only=True)

    class Meta:
        model = Course
        fields = '__all__'
