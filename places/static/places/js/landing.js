const { createApp } = Vue;

// AI 맞춤 코스 설문 상수
const MEAL_OPTIONS = [
    { value: '아침',   label: '🍳 아침',   startHour: 6,  endHour: 10 },
    { value: '브런치', label: '🥐 브런치', startHour: 10, endHour: 13 },
    { value: '점심',   label: '🍚 점심',   startHour: 11, endHour: 15 },
    { value: '저녁',   label: '🍽️ 저녁',  startHour: 17, endHour: 21 },
    { value: '야식',   label: '🍜 야식',   startHour: 21, endHour: 26 },
];
const CATEGORY_OPTIONS = [
    '카페', '맛집', '명소', '전시', '공원', '액티비티',
    '쇼핑', '바/술집', '디저트', '문화생활', '산책', '전망',
];
const PEOPLE_TYPES = ['연인', '친구', '가족', '직장 동료', '혼자', '모임/단체'];

createApp({
    compilerOptions: {
        delimiters: ['[[', ']]']
    },
    data() {
        return {
            mode: 'ai', // 'ai', 'search', 'popular'
            user: null,
            authenticated: false,
            showLoginModal: false,
            loginUsername: '',
            loginPassword: '',
            loginError: '',
            csrfToken: '',
            activeGroup: null,
            activeGroupId: null,
            groupsList: [],
            showSignupModal: false,
                signupUsername: '',
                signupLastName: '',
                signupFirstName: '',
                signupPassword: '',
                signupPasswordConfirm: '',
                signupEmail: '',
                signupStatus: '',
                signupError: '',
                usernameChecked: false,
                checkingUsername: false,
                signupUsernameMessage: '',
            
            region: '',
            // AI 맞춤 코스 설문 상태
            aiStep: 1,
            meetingTime: '',
            selectedMeals: [],
            selectedCategories: [],
            categorySearch: '',
            peopleType: '',
            generatingCourse: false,
            aiLoadingMessages: [
                '가고 싶은 동네의 장소들을 모으고 있어요...',
                '취향에 맞는 동선을 짜는 중이에요...',
                '거리와 평점을 확인하고 있어요...',
                '거의 다 됐어요!'
            ],
            aiLoadingIndex: 0,
            popularCourses: [],

            showEnterModal: false,
            showGroupModal: false,
            showNewGroupModal: false,
            newGroupName: '',
            newGroupType: 'couple',
            friendsList: [],
            selectedInvitees: [],
            groupInvitations: [],
            inviteOpenGroupId: null,
            existingInviteSelected: [],
            popularDrag: {
                active: false,
                moved: false,
                startX: 0,
                scrollLeft: 0
            },
            
            showAiModal: false,
            showPopularModal: false
        };
    },
    mounted() {
        this.fetchCurrentUser();
        this.fetchPopularCourses();
        
        // Load initial values from URL query if present
        const urlParams = new URLSearchParams(window.location.search);
        if (urlParams.has('region')) this.region = urlParams.get('region');
        if (urlParams.get('login') === '1') {
            this.showLoginModal = true;
            urlParams.delete('login');
            const query = urlParams.toString();
            window.history.replaceState({}, '', `${window.location.pathname}${query ? `?${query}` : ''}`);
        }
        this.handleSocialLoginError(urlParams);
    },
    watch: {
        mode(newMode) {
            if (newMode === 'popular') {
                this.fetchPopularCourses();
            }
        },
        signupUsername() {
            // 아이디가 변경되면 중복확인 결과를 무효화한다
            this.usernameChecked = false;
            this.signupUsernameMessage = '';
        },
        meetingTime() {
            // 만남 시간보다 이른 식사 선택은 무효화한다
            const allowed = this.availableMeals.map(m => m.value);
            this.selectedMeals = this.selectedMeals.filter(v => allowed.includes(v));
        }
    },
    computed: {
        peopleTypes() {
            return PEOPLE_TYPES;
        },
        meetingHour() {
            if (!this.meetingTime) return null;
            const h = parseInt(this.meetingTime.split(':')[0], 10);
            return isNaN(h) ? null : h;
        },
        availableMeals() {
            // 시간 미선택 시 전체 노출, 선택 시 만남 시간 이후의 식사만 노출
            if (this.meetingHour === null) return MEAL_OPTIONS;
            return MEAL_OPTIONS.filter(m => m.endHour >= this.meetingHour);
        },
        filteredCategories() {
            const q = this.categorySearch.trim().toLowerCase();
            if (!q) return CATEGORY_OPTIONS;
            return CATEGORY_OPTIONS.filter(c => c.toLowerCase().includes(q));
        }
    },
    methods: {
        fetchCurrentUser() {
            fetch('/api/users/current/')
                .then(res => res.json())
                .then(data => {
                    this.user = data.user;
                    this.authenticated = data.authenticated;
                    this.activeGroup = data.active_group;
                    this.activeGroupId = data.active_group ? data.active_group.id : null;

                    if (this.authenticated) {
                        this.fetchGroups();
                        this.fetchFriends();
                        this.fetchInvitations();
                    } else {
                        this.groupsList = [];
                        this.friendsList = [];
                        this.groupInvitations = [];
                    }
                })
                .catch(err => console.error("Error fetching user:", err));
        },
        handleSocialLoginError(urlParams) {
            const socialError = urlParams.get('social_error');
            if (!socialError) return;

            const messages = {
                google_config: 'Google OAuth 설정이 필요합니다. GOOGLE_CLIENT_ID와 GOOGLE_CLIENT_SECRET을 .env에 설정해주세요.',
                kakao_config: 'Kakao OAuth 설정이 필요합니다. KAKAO_REST_API_KEY를 .env에 설정해주세요.',
                google: 'Google 로그인에 실패했습니다. 다시 시도해주세요.',
                kakao: 'Kakao 로그인에 실패했습니다. 다시 시도해주세요.'
            };
            const detail = urlParams.get('social_error_detail');
            this.loginError = detail ? `${messages[socialError] || '소셜 로그인에 실패했습니다.'} (${detail})` : (messages[socialError] || '소셜 로그인에 실패했습니다.');
            this.showLoginModal = true;
            urlParams.delete('social_error');
            urlParams.delete('social_error_detail');
            const query = urlParams.toString();
            window.history.replaceState({}, '', `${window.location.pathname}${query ? `?${query}` : ''}`);
        },
            async checkUsername() {
                this.signupError = '';
                this.usernameChecked = false;
                this.signupUsernameMessage = '';
                const username = this.signupUsername.trim();
                if (!username) {
                    this.signupUsernameMessage = '아이디를 입력해주세요.';
                    return;
                }
                this.checkingUsername = true;
                try {
                    const res = await fetch(`/api/users/check-username/?username=${encodeURIComponent(username)}`);
                    const data = await res.json().catch(() => ({}));
                    if (!res.ok) {
                        throw new Error(data.error || '중복확인에 실패했습니다.');
                    }
                    this.usernameChecked = data.available;
                    this.signupUsernameMessage = data.message;
                } catch (err) {
                    this.usernameChecked = false;
                    this.signupUsernameMessage = err.message;
                } finally {
                    this.checkingUsername = false;
                }
            },
            async signup() {
                this.signupError = '';
                if (!this.signupUsername || !this.signupPassword || !this.signupPasswordConfirm) {
                    this.signupError = '아이디, 비밀번호, 비밀번호 확인이 모두 필요합니다.';
                    return;
                }
                if (!this.usernameChecked) {
                    this.signupError = '아이디 중복확인을 진행해주세요.';
                    return;
                }
                if (this.signupPassword !== this.signupPasswordConfirm) {
                    this.signupError = '비밀번호가 일치하지 않습니다.';
                    return;
                }
                try {
                    const res = await fetch('/api/users/signup/', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': this.getCsrfToken()
                        },
                        body: JSON.stringify({
                            username: this.signupUsername,
                            password: this.signupPassword,
                            password_confirm: this.signupPasswordConfirm,
                            email: this.signupEmail,
                            status: this.signupStatus,
                            last_name: this.signupLastName,
                            first_name: this.signupFirstName
                        })
                    });
                    if (!res.ok) {
                        const data = await res.json().catch(() => ({}));
                        throw new Error(data.error || '회원가입에 실패했습니다.');
                    }
                    const data = await res.json();
                    this.setCsrfToken(data.csrf_token);
                    this.showSignupModal = false;
                    this.showLoginModal = false;
                    this.signupUsername = '';
                    this.signupLastName = '';
                    this.signupFirstName = '';
                    this.signupPassword = '';
                    this.signupPasswordConfirm = '';
                    this.signupEmail = '';
                    this.signupStatus = '';
                    this.usernameChecked = false;
                    this.signupUsernameMessage = '';
                    this.fetchCurrentUser();
                } catch (err) {
                    this.signupError = err.message;
                }
            },
        fetchGroups() {
            fetch('/api/groups/')
                .then(res => res.json())
                .then(data => {
                    this.groupsList = data;
                })
                .catch(err => console.error("Error fetching groups:", err));
        },
        fetchPopularCourses() {
            fetch('/api/courses/popular/')
                .then(res => res.json())
                .then(data => {
                    this.popularCourses = data;
                })
                .catch(err => console.error("Error fetching popular courses:", err));
        },
        switchGroup() {
            if (!this.authenticated) {
                this.showLoginModal = true;
                return;
            }
            fetch('/api/groups/switch/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({ group_id: this.activeGroupId })
            })
            .then(res => res.json())
            .then(() => {
                this.fetchCurrentUser();
            })
            .catch(err => console.error("Error switching group:", err));
        },
        fetchFriends() {
            fetch('/api/friends/')
                .then(res => res.ok ? res.json() : { friends: [] })
                .then(data => { this.friendsList = data.friends || []; })
                .catch(err => console.error("Error fetching friends:", err));
        },
        fetchInvitations() {
            fetch('/api/groups/invitations/')
                .then(res => res.ok ? res.json() : { invitations: [] })
                .then(data => { this.groupInvitations = data.invitations || []; })
                .catch(err => console.error("Error fetching invitations:", err));
        },
        respondInvitation(membershipId, action) {
            fetch(`/api/groups/invitations/${membershipId}/respond/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({ action })
            })
            .then(res => res.json())
            .then(() => {
                this.fetchInvitations();
                this.fetchCurrentUser();
            })
            .catch(err => console.error("Error responding to invitation:", err));
        },
        toggleInvitee(username) {
            const idx = this.selectedInvitees.indexOf(username);
            if (idx > -1) this.selectedInvitees.splice(idx, 1);
            else this.selectedInvitees.push(username);
        },
        toggleExistingInvitee(username) {
            const idx = this.existingInviteSelected.indexOf(username);
            if (idx > -1) this.existingInviteSelected.splice(idx, 1);
            else this.existingInviteSelected.push(username);
        },
        toggleInvitePanel(groupId) {
            if (this.inviteOpenGroupId === groupId) {
                this.inviteOpenGroupId = null;
            } else {
                this.inviteOpenGroupId = groupId;
                this.existingInviteSelected = [];
                this.fetchFriends();
            }
        },
        selectActiveGroup(groupId) {
            this.activeGroupId = groupId;
            this.switchGroup();
        },
        inviteToGroup(groupId) {
            if (!this.existingInviteSelected.length) return;
            fetch(`/api/groups/${groupId}/invite/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({ invitee_usernames: this.existingInviteSelected })
            })
            .then(res => res.json())
            .then(data => {
                alert(data.message || '초대를 완료했습니다.');
                this.inviteOpenGroupId = null;
                this.existingInviteSelected = [];
            })
            .catch(err => console.error("Error inviting to group:", err));
        },
        openGroupModal() {
            if (!this.authenticated) {
                this.showLoginModal = true;
                return;
            }
            this.fetchFriends();
            this.fetchInvitations();
            this.inviteOpenGroupId = null;
            this.showGroupModal = true;
        },
        openNewGroupModal() {
            this.fetchFriends();
            this.newGroupName = '';
            this.newGroupType = 'couple';
            this.selectedInvitees = [];
            this.showGroupModal = false;
            this.showNewGroupModal = true;
        },
        createGroup() {
            if (!this.authenticated) {
                this.showNewGroupModal = false;
                this.showLoginModal = true;
                return;
            }
            if (!this.newGroupName) return;
            fetch('/api/groups/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({
                    name: this.newGroupName,
                    type: this.newGroupType,
                    invitee_usernames: this.selectedInvitees
                })
            })
            .then(res => res.json())
            .then(data => {
                this.showNewGroupModal = false;
                this.newGroupName = '';
                this.selectedInvitees = [];
                this.fetchCurrentUser();
            })
            .catch(err => console.error("Error creating group:", err));
        },
        async login() {
            this.loginError = '';
            if (!this.loginUsername || !this.loginPassword) {
                this.loginError = '아이디와 비밀번호를 모두 입력해주세요.';
                return;
            }
            try {
                const res = await fetch('/api/users/login/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': this.getCsrfToken()
                    },
                    body: JSON.stringify({
                        username: this.loginUsername,
                        password: this.loginPassword
                    })
                });
                if (!res.ok) {
                    const data = await res.json().catch(() => ({}));
                    throw new Error(data.error || '로그인에 실패했습니다.');
                }
                const data = await res.json();
                this.setCsrfToken(data.csrf_token);
                this.showLoginModal = false;
                this.loginUsername = '';
                this.loginPassword = '';
                this.fetchCurrentUser();
            } catch (err) {
                this.loginError = err.message;
            }
        },
        async logout() {
            try {
                await fetch('/api/users/logout/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': this.getCsrfToken()
                    }
                });
                this.authenticated = false;
                this.user = null;
                this.activeGroup = null;
                this.activeGroupId = null;
                this.groupsList = [];
                this.fetchCurrentUser();
            } catch (err) {
                console.error('Logout failed:', err);
            }
        },
        socialLogin(provider) {
            const nextUrl = encodeURIComponent(window.location.pathname + window.location.search);
            window.location.href = `/api/users/social-login/${provider}/?next=${nextUrl}`;
        },
        socialSignup(provider) {
            if (this.authenticated) return;
            this.socialLogin(provider);
        },
        aiNext() {
            if (this.aiStep < 5) this.aiStep++;
        },
        aiPrev() {
            if (this.aiStep > 1) this.aiStep--;
        },
        toggleMeal(value) {
            const i = this.selectedMeals.indexOf(value);
            if (i >= 0) this.selectedMeals.splice(i, 1);
            else this.selectedMeals.push(value);
        },
        toggleCategory(value) {
            const i = this.selectedCategories.indexOf(value);
            if (i >= 0) this.selectedCategories.splice(i, 1);
            else this.selectedCategories.push(value);
        },
        generatePersonalizedCourse() {
            if (!this.region) {
                alert("지역을 입력해주세요.");
                this.aiStep = 1;
                return;
            }
            this.generatingCourse = true;
            // 낙관적 UI: 응답을 기다리는 동안 로딩 메시지를 순환시켜 멈춘 느낌을 없앤다
            this.aiLoadingIndex = 0;
            this._aiLoadingTimer = setInterval(() => {
                this.aiLoadingIndex = (this.aiLoadingIndex + 1) % this.aiLoadingMessages.length;
            }, 1500);

            fetch('/api/generate-course-personalized/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({
                    region: this.region,
                    meeting_time: this.meetingTime,
                    meals: this.selectedMeals,
                    categories: this.selectedCategories,
                    people_type: this.peopleType,
                    group_id: this.activeGroupId
                })
            })
            .then(res => {
                if (res.ok) return res.json();
                return res.json()
                    .catch(() => { throw new Error("코스 생성 실패"); })
                    .then(e => { throw new Error(e.error || "코스 생성 실패"); });
            })
            .then(data => {
                window.location.href = `/courses/${data.course_id}/`;
            })
            .catch(err => {
                alert(err.message || "AI 코스 생성 도중 문제가 발생했습니다. 다시 시도해 주세요.");
                console.error(err);
            })
            .finally(() => {
                this.generatingCourse = false;
                if (this._aiLoadingTimer) {
                    clearInterval(this._aiLoadingTimer);
                    this._aiLoadingTimer = null;
                }
            });
        },
        openAiModal() {
            // 설문 상태 초기화 (region은 URL 프리필을 유지)
            this.aiStep = 1;
            this.meetingTime = '';
            this.selectedMeals = [];
            this.selectedCategories = [];
            this.categorySearch = '';
            this.peopleType = '';
            this.showAiModal = true;
        },
        openPopularModal() {
            this.showPopularModal = true;
            this.fetchPopularCourses();
        },
        goToSearchWorkspace() {
            if (!this.authenticated) {
                this.showLoginModal = true;
                return;
            }
            // 그룹으로 갈지 혼자 갈지 선택하는 모달을 띄운다
            this.fetchGroups();
            this.showEnterModal = true;
        },
        enterWithGroup(groupId) {
            // 그룹을 활성화한 뒤 탐색 페이지로 이동
            fetch('/api/groups/switch/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({ group_id: groupId })
            })
            .then(res => {
                if (!res.ok) throw new Error('그룹 전환에 실패했습니다.');
                window.location.href = '/search/';
            })
            .catch(err => console.error('Error entering group:', err));
        },
        enterSolo() {
            // '혼자 가기' 모드로 진입 (그룹 해제) 후 탐색 페이지로 이동
            fetch('/api/groups/solo/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                }
            })
            .then(res => {
                if (!res.ok) throw new Error('혼자 가기 전환에 실패했습니다.');
                window.location.href = '/search/';
            })
            .catch(err => console.error('Error entering solo mode:', err));
        },
        openCreateGroupFromEnter() {
            this.showEnterModal = false;
            this.openGroupModal();
        },
        viewCourse(courseId) {
            if (this.popularDrag.moved) return;
            window.location.href = `/courses/${courseId}/?view=1`;
        },
        getCourseRegion(course) {
            const firstAddress = course && course.details && course.details[0] && course.details[0].place
                ? course.details[0].place.address
                : '';
            if (!firstAddress) return '코스 지도';
            const parts = firstAddress.split(/\s+/).filter(Boolean);
            return parts.slice(0, 2).join(' ') || parts[0] || '코스 지도';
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
        getPointerX(event) {
            return event.touches && event.touches.length ? event.touches[0].pageX : event.pageX;
        },
        startPopularDrag(event) {
            const strip = this.$refs.popularStrip;
            if (!strip) return;
            this.popularDrag.active = true;
            this.popularDrag.moved = false;
            this.popularDrag.startX = this.getPointerX(event);
            this.popularDrag.scrollLeft = strip.scrollLeft;
            strip.classList.add('dragging');
        },
        movePopularDrag(event) {
            const strip = this.$refs.popularStrip;
            if (!strip || !this.popularDrag.active) return;
            const delta = this.getPointerX(event) - this.popularDrag.startX;
            if (Math.abs(delta) > 4) this.popularDrag.moved = true;
            strip.scrollLeft = this.popularDrag.scrollLeft - delta;
        },
        endPopularDrag() {
            const strip = this.$refs.popularStrip;
            if (strip) strip.classList.remove('dragging');
            if (!this.popularDrag.active) return;
            this.popularDrag.active = false;
            setTimeout(() => {
                this.popularDrag.moved = false;
            }, 0);
        },
        getCsrfToken() {
            if (this.csrfToken) return this.csrfToken;
            const match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
            if (match) return decodeURIComponent(match[1]);
            const input = document.querySelector('[name=csrfmiddlewaretoken]');
            return input ? input.value : '';
        },
        setCsrfToken(token) {
            if (!token) return;
            this.csrfToken = token;
            const input = document.querySelector('[name=csrfmiddlewaretoken]');
            if (input) input.value = token;
        }
    }
}).mount('#app');
