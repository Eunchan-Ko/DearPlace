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
    creator_display_name = serializers.SerializerMethodField()
    like_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()

    def get_creator_display_name(self, obj):
        if not obj.creator:
            return ''
        return obj.creator.nickname or obj.creator.first_name or obj.creator.username

    def get_like_count(self, obj):
        return obj.saved_by.count()

    def get_is_liked(self, obj):
        user = self.context.get('user')
        return bool(user and obj.saved_by.filter(id=user.id).exists())

    class Meta:
        model = Course
        # embedding(벡터)은 응답에 내보내지 않는다(용량·DRF 직렬화 이슈 방지)
        exclude = ['embedding']
