const { createApp } = Vue;

createApp({
    compilerOptions: {
        delimiters: ['[[', ']]']
    },
    data() {
        return {
            user: null,
            authenticated: false,
            popularCourses: [],
            invitationCount: 0,
            needsNickname: false,
            showNicknameModal: false,
            nicknameSetup: '',
            nicknameSetupError: '',
            savingNickname: false
        };
    },
    mounted() {
        this.fetchCurrentUser();
        this.fetchPopularCourses();
    },
    methods: {
        getCsrfToken() {
            const match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
            if (match) return decodeURIComponent(match[1]);
            const input = document.querySelector('[name=csrfmiddlewaretoken]');
            return input ? input.value : '';
        },
        fetchCurrentUser() {
            fetch('/api/users/current/')
                .then(res => res.json())
                .then(data => {
                    this.user = data.user;
                    this.authenticated = data.authenticated;
                    this.needsNickname = Boolean(data.needs_nickname);
                    this.showNicknameModal = this.authenticated && this.needsNickname;
                    if (this.authenticated) this.fetchInvitations();
                })
                .catch(err => console.error('Error fetching user:', err));
        },
        async saveNickname() {
            this.nicknameSetupError = '';
            const nickname = this.nicknameSetup.trim();
            if (!nickname) {
                this.nicknameSetupError = '닉네임을 입력해주세요.';
                return;
            }
            this.savingNickname = true;
            try {
                const res = await fetch('/api/users/nickname/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': this.getCsrfToken()
                    },
                    body: JSON.stringify({ nickname })
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) throw new Error(data.error || '닉네임 설정에 실패했습니다.');
                this.user = data.user;
                this.needsNickname = false;
                this.showNicknameModal = false;
                this.nicknameSetup = '';
                this.fetchCurrentUser();
            } catch (err) {
                this.nicknameSetupError = err.message;
            } finally {
                this.savingNickname = false;
            }
        },
        fetchInvitations() {
            fetch('/api/groups/invitations/')
                .then(res => res.ok ? res.json() : { invitations: [] })
                .then(data => { this.invitationCount = (data.invitations || []).length; })
                .catch(err => console.error('Error fetching invitations:', err));
        },
        fetchPopularCourses() {
            fetch('/api/courses/popular/?limit=0')
                .then(res => res.json())
                .then(data => { this.popularCourses = data; })
                .catch(err => console.error('Error fetching popular courses:', err));
        },
        toggleCourseLike(course) {
            if (!this.authenticated) {
                window.location.href = '/?login=1';
                return;
            }
            fetch(`/api/courses/${course.id}/like/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({})
            })
            .then(res => {
                if (res.ok) return res.json();
                return res.json()
                    .catch(() => { throw new Error('좋아요 처리에 실패했습니다.'); })
                    .then(e => { throw new Error(e.error || '좋아요 처리에 실패했습니다.'); });
            })
            .then(data => {
                course.is_liked = data.is_liked;
                course.like_count = data.like_count;
                this.popularCourses.sort((a, b) => (b.like_count || 0) - (a.like_count || 0) || b.id - a.id);
            })
            .catch(err => {
                alert(err.message || '좋아요 처리에 실패했습니다.');
                console.error(err);
            });
        },
        viewCourse(courseId) {
            window.location.href = `/courses/${courseId}/?view=1`;
        },
        getCourseRegion(course) {
            const firstAddress = course && course.details && course.details[0] && course.details[0].place
                ? course.details[0].place.address
                : '';
            if (!firstAddress) return '코스 지역';
            const parts = firstAddress.split(/\s+/).filter(Boolean);
            return parts.slice(0, 2).join(' ') || parts[0] || '코스 지역';
        },
        getMiniMapPoints(course) {
            const details = (course && course.details ? course.details : [])
                .filter(d => d.place && d.place.lattitude != null && d.place.longtitude != null);
            if (!details.length) {
                return [
                    { x: 22, y: 68 },
                    { x: 52, y: 44 },
                    { x: 78, y: 30 }
                ];
            }

            const coords = details.map(d => ({
                lat: parseFloat(d.place.lattitude),
                lng: parseFloat(d.place.longtitude)
            })).filter(p => Number.isFinite(p.lat) && Number.isFinite(p.lng));

            if (!coords.length) return [{ x: 50, y: 50 }];
            const minLat = Math.min(...coords.map(p => p.lat));
            const maxLat = Math.max(...coords.map(p => p.lat));
            const minLng = Math.min(...coords.map(p => p.lng));
            const maxLng = Math.max(...coords.map(p => p.lng));
            const latRange = maxLat - minLat || 0.01;
            const lngRange = maxLng - minLng || 0.01;

            return coords.map(p => ({
                x: 16 + ((p.lng - minLng) / lngRange) * 68,
                y: 78 - ((p.lat - minLat) / latRange) * 56
            }));
        },
        getMiniMapPolyline(course) {
            return this.getMiniMapPoints(course).map(p => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
        },
        logout() {
            fetch('/api/users/logout/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                }
            }).then(() => {
                this.authenticated = false;
                this.user = null;
                this.invitationCount = 0;
                this.fetchPopularCourses();
            });
        }
    }
}).mount('#app');
