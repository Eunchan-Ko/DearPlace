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
    display_name = serializers.SerializerMethodField()
    profile_image_url = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = '__all__'

    def get_display_name(self, obj):
        if not obj.user:
            return ''
        return obj.user.nickname or obj.user.first_name or obj.user.username

    def get_profile_image_url(self, obj):
        # 익명 후기는 프로필 사진을 노출하지 않는다(신원 추정 방지).
        if obj.is_anonymous or not obj.user:
            return ''
        from accounts.views import _profile_image_url
        return _profile_image_url(obj.user)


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


class CourseCardSerializer(serializers.ModelSerializer):
    """목록(인기/추천 카드)용 경량 직렬화기.

    상세 페이지 전용인 ``reviews``를 빼고, 카드 미니맵/카운트에 필요한 ``details``만
    내보낸다. ``like_count``/``is_liked``는 N+1을 피하기 위해 뷰에서 미리 계산해 둔 값을
    사용한다(annotate된 ``like_total`` + 컨텍스트의 ``liked_ids`` 집합)."""

    details = CourseDetailSerializer(many=True, read_only=True)
    creator_username = serializers.CharField(source='creator.username', read_only=True)
    creator_display_name = serializers.SerializerMethodField()
    like_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()

    def get_creator_display_name(self, obj):
        if not obj.creator:
            return ''
        return obj.creator.nickname or obj.creator.first_name or obj.creator.username

    def get_like_count(self, obj):
        # 뷰에서 annotate(like_total)된 값을 우선 사용해 코스마다 COUNT 쿼리가 도는 것을 막는다.
        total = getattr(obj, 'like_total', None)
        return total if total is not None else obj.saved_by.count()

    def get_is_liked(self, obj):
        liked_ids = self.context.get('liked_ids')
        if liked_ids is not None:
            return obj.id in liked_ids
        user = self.context.get('user')
        return bool(user and obj.saved_by.filter(id=user.id).exists())

    class Meta:
        model = Course
        fields = [
            'id', 'llm_title', 'llm_description', 'theme', 'is_public', 'created_at',
            'creator', 'creator_username', 'creator_display_name',
            'like_count', 'is_liked', 'details',
        ]
