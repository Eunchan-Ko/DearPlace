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
    '카페', '테마카페', '맛집', '명소', '전시', '공원', '액티비티',
    '쇼핑', '바/술집', '디저트', '문화생활', '산책', '전망',
];
// 테마카페 유형 (백엔드 THEME_CAFE_TYPES 키와 일치해야 함)
const THEME_CAFE_TYPE_OPTIONS = ['사주/타로', '애견', '고양이', '이색동물', '보드게임', '방탈출', '만화', '키즈', '룸/멀티방'];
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
                signupNickname: '',
                signupLastName: '',
                signupFirstName: '',
                signupPassword: '',
                signupPasswordConfirm: '',
                signupEmail: '',
                signupStatus: '',
                signupError: '',
                usernameChecked: false,
                nicknameChecked: false,
                checkingUsername: false,
                checkingNickname: false,
                signupUsernameMessage: '',
                signupNicknameMessage: '',
            
            region: '',
            // AI 맞춤 코스 설문 상태
            aiStep: 1,
            meetingTime: '',
            showTimeMenu: false,
            pickPeriod: 'PM',
            pickHour12: 1,
            pickMinute: 0,
            selectedMeals: [],
            selectedCategories: [],
            categorySearch: '',
            selectedThemeCafes: [],
            themeCafeTypeOptions: THEME_CAFE_TYPE_OPTIONS,
            peopleType: '',
            isPublicCourse: false,
            generatingCourse: false,
            showCourseCompleteModal: false,
            generatedCourseId: null,
            generatedCourseTitle: '',
            aiLoadingMessages: [
                '가고 싶은 동네의 장소들을 모으고 있어요...',
                '취향에 맞는 동선을 짜는 중이에요...',
                '거리와 평점을 확인하고 있어요...',
                '거의 다 됐어요!'
            ],
            aiLoadingIndex: 0,
            popularCourses: [],
            recommendedCourses: [],
            needsNickname: false,
            showNicknameModal: false,
            nicknameSetup: '',
            nicknameSetupError: '',
            savingNickname: false,

            showEnterModal: false,
            showGroupModal: false,
            showNewGroupModal: false,
            showFriendAddModal: false,
            friendAddReturnModal: 'group',
            newGroupName: '',
            newGroupType: 'couple',
            friendsList: [],
            selectedInvitees: [],
            groupInvitations: [],
            inviteOpenGroupId: null,
            deletingGroupId: null,
            existingInviteSelected: [],
            friendSearchQuery: '',
            friendSearchResults: [],
            friendSearchPerformed: false,
            friendSearchLoading: false,
            friendAddMessage: '',
            friendAddingUsername: '',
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

        // 커스텀 시간 선택 메뉴: 바깥 영역 클릭 시 닫기
        this._timeMenuOutsideHandler = (e) => {
            if (this.showTimeMenu && !e.target.closest('.refined-time-picker')) {
                this.showTimeMenu = false;
            }
        };
        document.addEventListener('click', this._timeMenuOutsideHandler);
    },
    beforeUnmount() {
        if (this._timeMenuOutsideHandler) {
            document.removeEventListener('click', this._timeMenuOutsideHandler);
        }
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
        signupNickname() {
            this.nicknameChecked = false;
            this.signupNicknameMessage = '';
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
        },
        isThemeCafeSelected() {
            return this.selectedCategories.includes('테마카페');
        },
        hours12() {
            return [12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
        },
        pickPreview() {
            // 드롭다운에서 현재 강조된 작업용 선택값을 표시 (확정 전에도 미리보기)
            return `${this.pickPeriod === 'AM' ? '오전' : '오후'} ${this.pickHour12}:${String(this.pickMinute).padStart(2, '0')}`;
        },
        minuteSteps() {
            return [0, 10, 20, 30, 40, 50];
        }
    },
    methods: {
        fetchCurrentUser() {
            fetch('/api/users/current/')
                .then(res => res.json())
                .then(data => {
                    this.user = data.user;
                    this.authenticated = data.authenticated;
                    this.needsNickname = Boolean(data.needs_nickname);
                    this.showNicknameModal = this.authenticated && this.needsNickname;
                    this.activeGroup = data.active_group;
                    this.activeGroupId = data.active_group ? data.active_group.id : null;

                    if (this.authenticated) {
                        this.fetchGroups();
                        this.fetchFriends();
                        this.fetchInvitations();
                        this.fetchRecommendedCourses();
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
            async checkNickname() {
                this.signupError = '';
                this.nicknameChecked = false;
                this.signupNicknameMessage = '';
                const nickname = this.signupNickname.trim();
                if (!nickname) {
                    this.signupNicknameMessage = '닉네임을 입력해주세요.';
                    return;
                }
                this.checkingNickname = true;
                try {
                    const res = await fetch(`/api/users/check-nickname/?nickname=${encodeURIComponent(nickname)}`);
                    const data = await res.json().catch(() => ({}));
                    if (!res.ok) {
                        throw new Error(data.error || '닉네임 중복확인에 실패했습니다.');
                    }
                    this.nicknameChecked = data.available;
                    this.signupNicknameMessage = data.message;
                } catch (err) {
                    this.nicknameChecked = false;
                    this.signupNicknameMessage = err.message;
                } finally {
                    this.checkingNickname = false;
                }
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
                    if (!res.ok) {
                        throw new Error(data.error || '닉네임 설정에 실패했습니다.');
                    }
                    this.setCsrfToken(data.csrf_token);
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
            async signup() {
                this.signupError = '';
                if (!this.signupUsername || !this.signupNickname || !this.signupPassword || !this.signupPasswordConfirm) {
                    this.signupError = '아이디, 닉네임, 비밀번호, 비밀번호 확인이 모두 필요합니다.';
                    return;
                }
                if (!this.usernameChecked) {
                    this.signupError = '아이디 중복확인을 진행해주세요.';
                    return;
                }
                if (!this.nicknameChecked) {
                    this.signupError = '닉네임 중복확인을 진행해주세요.';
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
                            nickname: this.signupNickname,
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
                    this.signupNickname = '';
                    this.signupLastName = '';
                    this.signupFirstName = '';
                    this.signupPassword = '';
                    this.signupPasswordConfirm = '';
                    this.signupEmail = '';
                    this.signupStatus = '';
                    this.usernameChecked = false;
                    this.nicknameChecked = false;
                    this.signupUsernameMessage = '';
                    this.signupNicknameMessage = '';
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
        // 그룹 유형별 아이콘: 연인=커플(하트), 친구=사람들, 가족=가족
        groupIcon(type) {
            const icons = { couple: '💑', friends: '👥', family: '👨‍👩‍👧‍👦' };
            return icons[type] || '👥';
        },
        fetchPopularCourses() {
            fetch('/api/courses/popular/?limit=5')
                .then(res => res.json())
                .then(data => {
                    this.popularCourses = data;
                })
                .catch(err => console.error("Error fetching popular courses:", err));
        },
        fetchRecommendedCourses() {
            fetch('/api/courses/recommended/?limit=6')
                .then(res => res.json())
                .then(data => {
                    this.recommendedCourses = Array.isArray(data) ? data : [];
                })
                .catch(err => console.error("Error fetching recommended courses:", err));
        },
        toggleCourseLike(course) {
            if (!this.authenticated) {
                this.showLoginModal = true;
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
                    .catch(() => { throw new Error("좋아요 처리에 실패했습니다."); })
                    .then(e => { throw new Error(e.error || "좋아요 처리에 실패했습니다."); });
            })
            .then(data => {
                course.is_liked = data.is_liked;
                course.like_count = data.like_count;
            })
            .catch(err => {
                alert(err.message || "좋아요 처리에 실패했습니다.");
                console.error(err);
            });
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
        openFriendAddModal() {
            this.friendSearchQuery = '';
            this.friendSearchResults = [];
            this.friendSearchPerformed = false;
            this.friendAddMessage = '';
            this.friendAddReturnModal = this.showNewGroupModal ? 'newGroup' : 'group';
            this.showGroupModal = false;
            this.showNewGroupModal = false;
            this.showFriendAddModal = true;
        },
        closeFriendAddModal() {
            this.showFriendAddModal = false;
            this.fetchFriends();
            if (this.friendAddReturnModal === 'newGroup') {
                this.showNewGroupModal = true;
            } else {
                this.showGroupModal = true;
            }
        },
        searchFriendsForAdd() {
            const query = this.friendSearchQuery.trim();
            if (!query) return;
            this.friendSearchLoading = true;
            this.friendAddMessage = '';
            fetch(`/api/users/search/?q=${encodeURIComponent(query)}`)
                .then(res => {
                    if (!res.ok) throw new Error('친구 검색에 실패했습니다.');
                    return res.json();
                })
                .then(data => {
                    this.friendSearchResults = data;
                    this.friendSearchPerformed = true;
                })
                .catch(err => {
                    this.friendAddMessage = err.message;
                    this.friendSearchResults = [];
                    this.friendSearchPerformed = true;
                })
                .finally(() => {
                    this.friendSearchLoading = false;
                });
        },
        addFriendFromSearch(result) {
            if (!result || result.is_friend) return;
            const nickname = result.user.nickname || result.user.display_name || result.user.username;
            this.friendAddingUsername = result.user.username;
            this.friendAddMessage = '';
            fetch('/api/friends/add/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({ nickname })
            })
            .then(res => res.json().then(data => {
                if (!res.ok) throw new Error(data.error || '친구 추가에 실패했습니다.');
                return data;
            }))
            .then(data => {
                result.is_friend = true;
                result.relationship = { state: 'friend' };
                this.friendAddMessage = data.message || '친구로 추가했습니다.';
                this.fetchFriends();
            })
            .catch(err => {
                this.friendAddMessage = err.message;
            })
            .finally(() => {
                this.friendAddingUsername = '';
            });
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
        deleteGroup(group) {
            if (!group || !group.id || this.deletingGroupId) return;
            if (!confirm(`'${group.name}' 그룹을 삭제할까요? 삭제한 그룹은 복구할 수 없습니다.`)) return;

            this.deletingGroupId = group.id;
            fetch(`/api/groups/${group.id}/`, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                }
            })
            .then(res => res.json().then(data => {
                if (!res.ok) throw new Error(data.error || '그룹 삭제에 실패했습니다.');
                return data;
            }))
            .then(data => {
                alert(data.message || '그룹이 삭제되었습니다.');
                this.inviteOpenGroupId = null;
                this.existingInviteSelected = [];
                this.fetchGroups();
                this.fetchCurrentUser();
            })
            .catch(err => {
                alert(err.message || '그룹 삭제에 실패했습니다.');
                console.error("Error deleting group:", err);
            })
            .finally(() => {
                this.deletingGroupId = null;
            });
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
        formatMeetingTime(value) {
            // "HH:MM"(24h) → "오전/오후 h:MM" 표시용
            if (!value) return '';
            const [hStr, mStr] = value.split(':');
            const h = parseInt(hStr, 10);
            const period = h < 12 ? '오전' : '오후';
            const h12 = h % 12 === 0 ? 12 : h % 12;
            return `${period} ${h12}:${mStr}`;
        },
        toggleTimeMenu() {
            this.showTimeMenu = !this.showTimeMenu;
            if (this.showTimeMenu) {
                // 메뉴를 열 때 현재 선택값(없으면 기본 오후 6:00)을 작업용 상태로 동기화
                if (this.meetingTime) {
                    const [H, M] = this.meetingTime.split(':').map(Number);
                    this.pickPeriod = H < 12 ? 'AM' : 'PM';
                    this.pickHour12 = H % 12 === 0 ? 12 : H % 12;
                    this.pickMinute = M;
                } else {
                    this.pickPeriod = 'PM';
                    this.pickHour12 = 1;
                    this.pickMinute = 0;
                }
                // 선택된 시·분 셀이 보이도록 컬럼 스크롤
                this.scrollActiveTimeCells();
            }
        },
        scrollActiveTimeCells() {
            this.$nextTick(() => {
                const menu = this.$refs.timeMenu;
                if (!menu) return;
                menu.querySelectorAll('.time-cell.active').forEach(cell => {
                    const scroll = cell.parentElement;
                    scroll.scrollTop = cell.offsetTop - scroll.clientHeight / 2 + cell.clientHeight / 2;
                });
            });
        },
        commitMeetingTime() {
            // 작업용(오전/오후·시·분) 선택을 "HH:MM" 24시간 포맷으로 확정
            let h = this.pickHour12 % 12;
            if (this.pickPeriod === 'PM') h += 12;
            this.meetingTime = `${String(h).padStart(2, '0')}:${String(this.pickMinute).padStart(2, '0')}`;
        },
        setPeriod(p) {
            this.pickPeriod = p;
            if (p === 'PM') this.pickHour12 = 1;
            this.commitMeetingTime();
            this.scrollActiveTimeCells();
        },
        setHour(h) {
            this.pickHour12 = h;
            this.commitMeetingTime();
        },
        setMinute(m) {
            this.pickMinute = m;
            this.commitMeetingTime();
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
            // 테마카페를 해제하면 선택했던 테마 유형도 초기화
            if (value === '테마카페' && !this.selectedCategories.includes('테마카페')) {
                this.selectedThemeCafes = [];
            }
        },
        toggleThemeCafe(value) {
            const i = this.selectedThemeCafes.indexOf(value);
            if (i >= 0) this.selectedThemeCafes.splice(i, 1);
            else this.selectedThemeCafes.push(value);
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
                    theme_cafes: this.isThemeCafeSelected ? this.selectedThemeCafes : [],
                    people_type: this.peopleType,
                    group_id: this.activeGroupId,
                    is_public: false
                })
            })
            .then(res => {
                if (res.ok) return res.json();
                return res.json()
                    .catch(() => { throw new Error("코스 생성 실패"); })
                    .then(e => { throw new Error(e.error || "코스 생성 실패"); });
            })
            .then(data => {
                this.generatedCourseId = data.course_id;
                this.generatedCourseTitle = data.llm_title || '생성된 코스';
                this.showAiModal = false;
                this.showCourseCompleteModal = true;
                this.fetchPopularCourses();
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
            this.showTimeMenu = false;
            this.selectedMeals = [];
            this.selectedCategories = [];
            this.categorySearch = '';
            this.selectedThemeCafes = [];
            this.peopleType = '';
            this.isPublicCourse = false;
            this.showAiModal = true;
        },
        goToGeneratedCourse() {
            if (!this.generatedCourseId) return;
            window.location.href = `/courses/${this.generatedCourseId}/`;
        },
        openPopularModal() {
            window.location.href = '/popular-courses/';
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
