const { createApp } = Vue;

createApp({
    compilerOptions: {
        delimiters: ['[[', ']]']
    },
    data() {
        return {
            profileUsername: window.PROFILE_USERNAME,
            currentUser: null,
            authenticated: false,

            profile: { username: window.PROFILE_USERNAME, status: '', total_points: 0 },
            relationship: { state: 'anonymous' },
            canViewHearts: false,
            sharesGroup: false,

            likedPlaces: [],
            likedCourses: [],
            createdCourses: [],
            activeTab: 'places',
            courseTab: 'liked',

            myFriends: [],

            searchQuery: '',
            searchResults: [],
            searchPerformed: false,

            busy: false,
            toast: '',
            nicknameEditMode: false,
            nicknameDraft: '',
            nicknameChecked: false,
            nicknameMessage: '',
            checkingNickname: false,
            nicknameSaving: false,
            profileImageSaving: false,
            statusEditMode: false,
            statusDraft: '',
            statusSaving: false
        };
    },
    computed: {
        isOwner() {
            return this.relationship.state === 'self';
        },
        displayedCourses() {
            return this.courseTab === 'created' ? this.createdCourses : this.likedCourses;
        }
    },
    watch: {
        nicknameDraft() {
            this.nicknameChecked = false;
            this.nicknameMessage = '';
        }
    },
    mounted() {
        this.init();
    },
    methods: {
        getCsrfToken() {
            const match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
            if (match) return decodeURIComponent(match[1]);
            const input = document.querySelector('[name=csrfmiddlewaretoken]');
            return input ? input.value : '';
        },
        showToast(msg) {
            this.toast = msg;
            setTimeout(() => { this.toast = ''; }, 2500);
        },
        async init() {
            await this.fetchCurrentUser();
            await this.fetchProfile();
            if (this.canViewHearts) this.fetchLikedPlaces();
            if (this.relationship.state === 'self') this.fetchCourseLists();
            if (this.relationship.state === 'self') this.fetchFriends();
        },
        async fetchCurrentUser() {
            try {
                const res = await fetch('/api/users/current/');
                const data = await res.json();
                this.currentUser = data.user;
                this.authenticated = data.authenticated;
            } catch (e) { console.error('current user 조회 실패', e); }
        },
        async fetchProfile() {
            try {
                const res = await fetch(`/api/users/${encodeURIComponent(this.profileUsername)}/profile/`);
                if (!res.ok) throw new Error('프로필 조회 실패');
                const data = await res.json();
                this.profile = data.user;
                this.relationship = data.relationship;
                this.canViewHearts = data.can_view_hearts;
                this.sharesGroup = data.shares_group;
            } catch (e) { console.error(e); }
        },
        async fetchLikedPlaces() {
            try {
                const res = await fetch(`/api/users/${encodeURIComponent(this.profileUsername)}/hearts/`);
                if (!res.ok) return;
                this.likedPlaces = await res.json();
            } catch (e) { console.error('좋아요 장소 조회 실패', e); }
        },
        async fetchLikedCourses() {
            try {
                const res = await fetch('/api/courses/saved/');
                if (!res.ok) return;
                this.likedCourses = await res.json();
            } catch (e) { console.error('저장 코스 조회 실패', e); }
        },
        async fetchCreatedCourses() {
            try {
                const res = await fetch('/api/courses/created/');
                if (!res.ok) return;
                this.createdCourses = await res.json();
            } catch (e) { console.error('내가 만든 코스 조회 실패', e); }
        },
        async fetchCourseLists() {
            await Promise.all([
                this.fetchLikedCourses(),
                this.fetchCreatedCourses()
            ]);
        },
        async fetchFriends() {
            try {
                const res = await fetch('/api/friends/');
                if (!res.ok) return;
                const data = await res.json();
                this.myFriends = data.friends;
            } catch (e) { console.error('친구 목록 조회 실패', e); }
        },
        async postJson(url, body) {
            const res = await fetch(url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify(body || {})
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) throw new Error(data.error || '요청에 실패했습니다.');
            return data;
        },
        async refresh() {
            await this.fetchProfile();
            if (this.relationship.state === 'self') this.fetchFriends();
            if (this.relationship.state === 'self') this.fetchCourseLists();
            if (this.canViewHearts) this.fetchLikedPlaces();
            if (this.searchPerformed && this.searchQuery.trim()) this.searchUsers();
        },
        startNicknameEdit() {
            this.nicknameDraft = this.profile.nickname || this.profile.display_name || '';
            this.nicknameChecked = false;
            this.nicknameMessage = '';
            this.nicknameEditMode = true;
        },
        cancelNicknameEdit() {
            this.nicknameEditMode = false;
            this.nicknameDraft = '';
            this.nicknameChecked = false;
            this.nicknameMessage = '';
            this.checkingNickname = false;
        },
        async checkNicknameAvailability() {
            const nickname = this.nicknameDraft.trim();
            if (!nickname) {
                this.nicknameChecked = false;
                this.nicknameMessage = '닉네임을 입력해주세요.';
                return;
            }

            const currentNickname = (this.profile.nickname || this.profile.display_name || '').trim();
            if (nickname.toLowerCase() === currentNickname.toLowerCase()) {
                this.nicknameChecked = true;
                this.nicknameMessage = '현재 사용 중인 닉네임입니다.';
                return;
            }

            this.checkingNickname = true;
            this.nicknameChecked = false;
            this.nicknameMessage = '';
            try {
                const res = await fetch(`/api/users/check-nickname/?nickname=${encodeURIComponent(nickname)}`);
                const data = await res.json().catch(() => ({}));
                if (!res.ok) throw new Error(data.error || '닉네임 중복확인에 실패했습니다.');
                this.nicknameChecked = data.available;
                this.nicknameMessage = data.message;
            } catch (e) {
                this.nicknameChecked = false;
                this.nicknameMessage = e.message;
            } finally {
                this.checkingNickname = false;
            }
        },
        async saveNickname() {
            const nickname = this.nicknameDraft.trim();
            if (!nickname) {
                this.nicknameMessage = '닉네임을 입력해주세요.';
                return;
            }
            if (!this.nicknameChecked) {
                this.nicknameMessage = '닉네임 중복확인을 먼저 진행해주세요.';
                return;
            }
            this.nicknameSaving = true;
            this.nicknameMessage = '';
            try {
                const data = await this.postJson('/api/users/nickname/', { nickname });
                this.profile = data.user;
                this.currentUser = data.user;
                this.nicknameEditMode = false;
                this.nicknameDraft = '';
                this.nicknameChecked = false;
                this.nicknameMessage = '';
                this.showToast('닉네임이 변경되었습니다.');
            } catch (e) {
                this.nicknameChecked = false;
                this.nicknameMessage = e.message;
            } finally {
                this.nicknameSaving = false;
            }
        },
        startStatusEdit() {
            this.statusDraft = this.profile.status || '';
            this.statusEditMode = true;
        },
        cancelStatusEdit() {
            this.statusEditMode = false;
            this.statusDraft = '';
        },
        async saveStatus() {
            if (this.statusSaving) return;
            this.statusSaving = true;
            try {
                const data = await this.postJson('/api/users/status/', { status: this.statusDraft.trim() });
                this.profile = data.user;
                this.currentUser = data.user;
                this.statusEditMode = false;
                this.statusDraft = '';
                this.showToast(data.message || '상태 메시지가 변경되었습니다.');
            } catch (e) {
                this.showToast(e.message);
            } finally {
                this.statusSaving = false;
            }
        },
        async uploadProfileImage(event) {
            const file = event.target.files && event.target.files[0];
            if (!file) return;

            const formData = new FormData();
            formData.append('profile_image', file);
            this.profileImageSaving = true;
            try {
                const res = await fetch('/api/users/profile-image/', {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': this.getCsrfToken()
                    },
                    body: formData
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) throw new Error(data.error || '프로필 사진 변경에 실패했습니다.');
                this.profile = data.user;
                this.currentUser = data.user;
                this.showToast(data.message || '프로필 사진이 변경되었습니다.');
            } catch (e) {
                this.showToast(e.message);
            } finally {
                this.profileImageSaving = false;
                event.target.value = '';
            }
        },
        onSearchInput() {
            if (!this.searchQuery.trim()) {
                this.searchResults = [];
                this.searchPerformed = false;
            }
        },
        async searchUsers() {
            const q = this.searchQuery.trim();
            if (!q) { this.searchResults = []; this.searchPerformed = false; return; }
            try {
                const res = await fetch(`/api/users/search/?q=${encodeURIComponent(q)}`);
                if (!res.ok) return;
                this.searchResults = await res.json();
                this.searchPerformed = true;
            } catch (e) { console.error('유저 검색 실패', e); }
        },
        async addFriend(nickname) {
            if (!this.authenticated) { window.location.href = '/'; return; }
            this.busy = true;
            try {
                const data = await this.postJson('/api/friends/add/', { nickname });
                this.showToast(data.message);
                await this.refresh();
            } catch (e) { this.showToast(e.message); }
            finally { this.busy = false; }
        },
        async removeFriend(nickname) {
            this.busy = true;
            try {
                const data = await this.postJson('/api/friends/remove/', { nickname });
                this.showToast(data.message);
                await this.refresh();
            } catch (e) { this.showToast(e.message); }
            finally { this.busy = false; }
        },
        openLikedCourse(courseId) {
            window.location.href = `/courses/${courseId}/?view=1`;
        },
        openCreatedCourse(courseId) {
            window.location.href = `/courses/${courseId}/?edit=1`;
        },
        openDisplayedCourse(courseId) {
            if (this.courseTab === 'created') {
                this.openCreatedCourse(courseId);
            } else {
                this.openLikedCourse(courseId);
            }
        }
    }
}).mount('#app');
