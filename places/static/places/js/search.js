// 코스 만들기 설문 상수 (landing.js와 동일)
const MEAL_OPTIONS = [
    { value: '아침',   label: '🍳 아침',   startHour: 6,  endHour: 10 },
    { value: '브런치', label: '🥐 브런치', startHour: 10, endHour: 13 },
    { value: '점심',   label: '🍚 점심',   startHour: 11, endHour: 15 },
    { value: '저녁',   label: '🍽️ 저녁',  startHour: 17, endHour: 21 },
    { value: '야식',   label: '🍜 야식',   startHour: 21, endHour: 26 },
];
const PEOPLE_TYPES = ['연인', '친구', '가족', '직장 동료', '혼자', '모임/단체'];
// 그룹 type → 동행(people_type) 매핑
const GROUP_TYPE_PEOPLE = { couple: '연인', friends: '친구', family: '가족' };
// 그룹 유형별 아이콘: 연인=커플(하트), 친구=사람들, 가족=가족
const GROUP_TYPE_ICON = { couple: '💑', friends: '👥', family: '👨‍👩‍👧‍👦' };

// Helper functions (API calls)
async function fetchCurrentUser() {
    const res = await fetch('/api/users/current/');
    if (!res.ok) throw new Error("Failed to fetch user");
    return res.json();
}

async function fetchHearts() {
    const res = await fetch('/api/places/hearts/');
    if (!res.ok) throw new Error("Failed to fetch hearts");
    return res.json();
}

async function toggleHeartAPI(place, csrfToken) {
    const bodyData = {};
    if (place.id && !String(place.id).startsWith('kakao_')) {
        bodyData.place_id = place.id;
    } else {
        bodyData.place_data = {
            name: place.name,
            address: place.address,
            category: place.category,
            lattitude: place.lattitude,
            longtitude: place.longtitude,
            naver_place_url: place.url
        };
    }
    
    const res = await fetch('/api/places/heart/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken
        },
        body: JSON.stringify(bodyData)
    });
    if (!res.ok) throw new Error("Failed to toggle heart");
    return res.json();
}

async function generateCourseAPI(requestBody, csrfToken) {
    const res = await fetch('/api/generate-course-personalized/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken
        },
        body: JSON.stringify(requestBody)
    });
    if (!res.ok) throw new Error("코스 생성 실패");
    return res.json();
}

function checkMobileState(bottomSheetHeight) {
    const width = window.innerWidth;
    const isMobile = width < 768;
    if (!isMobile) {
        return { isMobile: false, bottomSheetHeight: 0 };
    }
    return { isMobile: true, bottomSheetHeight: bottomSheetHeight || 300 };
}

function calculateNewSheetHeight(startY, currentY, startHeight) {
    const delta = startY - currentY;
    const newHeight = Math.max(100, Math.min(window.innerHeight - 200, startHeight + delta));
    return newHeight;
}

function initKakaoMap(containerId, lat, lng, level) {
    const container = document.getElementById(containerId);
    const options = {
        center: new kakao.maps.LatLng(lat, lng),
        level: level
    };
    return new kakao.maps.Map(container, options);
}

function panToPlaceWithOffset(map, place, isMobile, bottomSheetHeight) {
    const lat = parseFloat(place.lattitude);
    const lng = parseFloat(place.longtitude);
    const latlng = new kakao.maps.LatLng(lat, lng);
    
    if (isMobile) {
        const proj = map.getProjection();
        if (proj) {
            const containerPoint = proj.pointFromCoords(latlng);
            containerPoint.y -= Math.round(bottomSheetHeight / 2);
            const offsetLatLng = proj.coordsFromPoint(containerPoint);
            map.setCenter(offsetLatLng);
        }
    } else {
        map.setCenter(latlng);
    }
}

function createMarker(map, place, type, onClickCallback) {
    const lat = parseFloat(place.lattitude);
    const lng = parseFloat(place.longtitude);
    const latlng = new kakao.maps.LatLng(lat, lng);
    
    let image = null;
    if (type === 'search') {
        image = new kakao.maps.MarkerImage(
            'data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%234299E1" width="32" height="32"><path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z"/><circle cx="12" cy="10" r="3" fill="white"/></svg>',
            new kakao.maps.Size(32, 32),
            { offset: new kakao.maps.Point(16, 32) }
        );
    } else if (type === 'heart') {
        image = new kakao.maps.MarkerImage(
            'data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23E86F86" width="32" height="32"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>',
            new kakao.maps.Size(32, 32),
            { offset: new kakao.maps.Point(16, 32) }
        );
    } else if (type === 'pin') {
        image = new kakao.maps.MarkerImage(
            'data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23FFA94D" width="32" height="32"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3" fill="white"/></svg>',
            new kakao.maps.Size(32, 32),
            { offset: new kakao.maps.Point(16, 32) }
        );
    } else if (type === 'group') {
        // 같은 그룹 구성원이 좋아요한 장소 - 보라색 마커
        image = new kakao.maps.MarkerImage(
            'data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%239B59B6" width="32" height="32"><path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z"/><circle cx="12" cy="10" r="3" fill="white"/></svg>',
            new kakao.maps.Size(32, 32),
            { offset: new kakao.maps.Point(16, 32) }
        );
    }
    
    const marker = new kakao.maps.Marker({
        position: latlng,
        image: image
    });
    
    marker.setMap(map);

    if (onClickCallback) {
        kakao.maps.event.addListener(marker, 'click', () => {
            onClickCallback(place);
        });
    }

    return { marker, latlng };
}

// 색상/채움 여부를 지정할 수 있는 하트 마커 (찜 등급별 색 구분용).
// hexNoHash: '#' 없는 색상값, filled: true=꽉 찬 하트 / false=빈 하트(테두리만)
const HEART_PATH = 'M14 24.3C7.9 19.7 4.1 16.2 4.1 11.4C4.1 8.1 6.5 5.8 9.7 5.8C11.6 5.8 13.2 6.8 14 8.4C14.8 6.8 16.4 5.8 18.3 5.8C21.5 5.8 23.9 8.1 23.9 11.4C23.9 16.2 20.1 19.7 14 24.3Z';
function buildHeartImage(hexNoHash, filled, size) {
    const s = size || 32;
    const fill = filled
        ? `fill="%23${hexNoHash}" stroke="white" stroke-width="1.8"`
        : `fill="white" stroke="%23${hexNoHash}" stroke-width="2"`;
    const url = 'data:image/svg+xml;utf8,'
        + `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 28" width="${s}" height="${s}">`
        + `<filter id="shadow" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="2" stdDeviation="1.4" flood-color="%23FF8FB3" flood-opacity="0.18"/></filter>`
        + `<circle cx="14" cy="14" r="13" fill="white" opacity="0.94"/>`
        + `<path d="${HEART_PATH}" ${fill} stroke-linejoin="round" filter="url(%23shadow)"/></svg>`;
    return new kakao.maps.MarkerImage(url, new kakao.maps.Size(s, s), { offset: new kakao.maps.Point(s / 2, s) });
}

function createCustomMarker(map, place, style, onClickCallback) {
    const lat = parseFloat(place.lattitude);
    const lng = parseFloat(place.longtitude);
    const latlng = new kakao.maps.LatLng(lat, lng);
    const marker = new kakao.maps.Marker({
        position: latlng,
        image: buildHeartImage(style.color.replace('#', ''), style.filled, style.size),
        zIndex: style.zIndex || 0
    });
    marker.setMap(map);
    if (onClickCallback) {
        kakao.maps.event.addListener(marker, 'click', () => onClickCallback(place));
    }
    return { marker, latlng };
}

function adjustMapBounds(map, bounds, isMobile, bottomSheetHeight) {
    if (isMobile) {
        const proj = map.getProjection();
        if (proj) {
            map.setBounds(bounds);
            const center = map.getCenter();
            const containerPoint = proj.pointFromCoords(center);
            containerPoint.y -= Math.round(bottomSheetHeight / 2);
            const offsetCenter = proj.coordsFromPoint(containerPoint);
            map.setCenter(offsetCenter);
        }
    } else {
        map.setBounds(bounds);
    }
}

const { createApp } = Vue;

createApp({
    compilerOptions: { delimiters: ['[[', ']]'] },
    computed: {
        sidebarStyle() {
            if (this.isMobile && this.bottomSheetHeight > 0) {
                return { height: `${this.bottomSheetHeight}px` };
            }
            return {};
        },
        canShowCourseActions() {
            if (!this.isGroupMode) return this.pinnedPlaces.length > 0;
            return Boolean(this.region) || this.pinnedPlaces.length > 0;
        },
        canGenerateCourse() {
            if (this.courseIdForAdd) return this.pinnedPlaces.length > 0;
            if (!this.isGroupMode) return this.pinnedPlaces.length > 0;
            return Boolean(this.region) || this.pinnedPlaces.length > 0;
        },
        // 그룹 모드 여부 (활성 그룹이 있으면 그룹 모드, 없으면 혼자 가기 모드)
        isGroupMode() {
            return Boolean(this.activeGroup) && !this.isSoloMode;
        },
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
        // 코스 생성에 사용할 지역 (URL region 우선, 없으면 오늘의 픽 주소에서 추론)
        resolvedRegion() {
            return this.region || this.inferRegionFromPinnedPlaces();
        }
    },
    watch: {
        meetingTime() {
            // 만남 시간보다 이른 식사 선택은 무효화한다
            const allowed = this.availableMeals.map(m => m.value);
            this.selectedMeals = this.selectedMeals.filter(v => allowed.includes(v));
        }
    },
    data() {
        return {
            user: null, authenticated: false, showLoginModal: false,
            loginUsername: '', loginPassword: '', loginError: '',
            csrfToken: '',
            showSignupModal: false,
            signupUsername: '', signupPassword: '', signupPasswordConfirm: '', signupEmail: '', signupStatus: '', signupError: '',
            region: '', theme: 'default', courseIdForAdd: null, searchQuery: '', searching: false, activeTab: 'results',
            searchResults: [], heartedPlaces: [], focusedPlace: null, pinnedPlaces: [],
            groupPlaces: [], groupsList: [], activeGroup: null, isSoloMode: false, showMyFavorites: true, showModeChooser: false,
            categories: ['음식점', '카페', '요리주점', '전시', '액티비티'], searchCategory: '', showReSearchBtn: false,
            map: null, markers: [], customOverlays: [], generating: false,
            isMobile: false, bottomSheetHeight: 0,
            // 코스 만들기 분기/설문 상태
            showBuilderModal: false, builderStep: 'choose',
            meetingTime: '', selectedMeals: [], addAttractionWalk: true, peopleType: '',
            generatingCourse: false,
            aiLoadingMessages: [
                '가고 싶은 동네의 장소들을 모으고 있어요...',
                '취향에 맞는 동선을 짜는 중이에요...',
                '거리와 평점을 확인하고 있어요...',
                '거의 다 됐어요!'
            ],
            aiLoadingIndex: 0, _aiLoadingTimer: null,
            // 닉네임 설정 모달
            needsNickname: false, showNicknameModal: false,
            invitationCount: 0,
            nicknameSetup: '', nicknameSetupError: '', savingNickname: false
        };
    },
    mounted() {
        const urlParams = new URLSearchParams(window.location.search);
        this.region = urlParams.get('region') || '';
        this.theme = urlParams.get('theme') || 'default';
        this.courseIdForAdd = urlParams.get('course_id');
        this.searchQuery = this.region ? `${this.region} 맛집` : '';
        this.handleSocialLoginError(urlParams);
        
        this.checkMobile();
        window.addEventListener('resize', this.checkMobile);
        
        this.loadUserData();
        this.loadKakaoMap();
    },
    beforeUnmount() {
        window.removeEventListener('resize', this.checkMobile);
        this.stopGroupPolling();
    },
    methods: {
        groupIcon(type) {
            return GROUP_TYPE_ICON[type] || '👥';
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
        async loadUserData() {
            try {
                const data = await fetchCurrentUser();
                this.user = data.user;
                this.authenticated = data.authenticated;
                this.activeGroup = data.active_group || null;
                this.isSoloMode = Boolean(data.solo);
                this.needsNickname = Boolean(data.needs_nickname);
                this.showNicknameModal = this.authenticated && this.needsNickname;
                if (this.authenticated) this.fetchInvitationCount();
                else this.invitationCount = 0;
                if (this.authenticated) {
                    // 개인 위시리스트(내가 찜한 곳)는 두 모드 모두에서 불러온다
                    this.loadHearts();
                    if (this.isGroupMode) {
                        // 그룹 모드: 그룹이 찜한 곳을 불러오고 주기적으로 동기화
                        this.loadGroupHearts();
                        this.startGroupPolling();
                        if (this.activeTab === 'results' && !this.searchResults.length) this.activeTab = 'group';
                    } else {
                        // 혼자 가기 모드: 그룹 데이터/폴링 정리
                        this.groupPlaces = [];
                        this.stopGroupPolling();
                    }
                } else {
                    this.heartedPlaces = [];
                    this.groupPlaces = [];
                    this.stopGroupPolling();
                    this.updateMarkers(true);
                }
            } catch(e) { console.error("Error loading user data:", e); }
        },
        // 모드에 맞는 찜 목록 재조회 (하트 토글 후 호출)
        reloadFavorites() {
            if (this.isGroupMode) this.loadGroupHearts();
            else this.loadHearts();
        },
        async fetchInvitationCount() {
            try {
                const res = await fetch('/api/groups/invitations/');
                if (!res.ok) return;
                const data = await res.json();
                this.invitationCount = (data.invitations || []).length;
            } catch (e) { console.error("Error loading invitations:", e); }
        },
        async fetchGroupsForModeChooser() {
            if (!this.authenticated) return;
            try {
                const res = await fetch('/api/groups/');
                if (!res.ok) return;
                this.groupsList = await res.json();
            } catch (e) {
                console.error("Error loading groups:", e);
            }
        },
        async toggleModeChooser() {
            if (!this.authenticated) {
                this.showLoginModal = true;
                return;
            }
            this.showModeChooser = !this.showModeChooser;
            if (this.showModeChooser) await this.fetchGroupsForModeChooser();
        },
        async switchSearchGroup(groupId) {
            if (!groupId) return;
            try {
                const res = await fetch('/api/groups/switch/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': this.getCsrfToken()
                    },
                    body: JSON.stringify({ group_id: groupId })
                });
                if (!res.ok) throw new Error('Failed to switch group');
                this.showModeChooser = false;
                await this.loadUserData();
            } catch (e) {
                console.error("Error switching group:", e);
            }
        },
        async enterSoloModeFromSearch() {
            try {
                const res = await fetch('/api/groups/solo/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': this.getCsrfToken()
                    }
                });
                if (!res.ok) throw new Error('Failed to enter solo mode');
                this.showModeChooser = false;
                await this.loadUserData();
            } catch (e) {
                console.error("Error entering solo mode:", e);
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
                this.loadUserData();
            } catch (err) {
                this.nicknameSetupError = err.message;
            } finally {
                this.savingNickname = false;
            }
        },
        async loadHearts() {
            try {
                // 항상 개인 찜(active_group=None)만 가져온다 (그룹 모드의 '내가 찜한 곳' 탭 포함)
                const res = await fetch('/api/places/hearts/?personal=1');
                if (!res.ok) return;
                this.heartedPlaces = await res.json();
                this.updateMarkers(true);
            } catch(e) { console.error("Error loading hearts:", e); }
        },
        async loadGroupHearts() {
            try {
                const res = await fetch('/api/places/group-hearts/');
                if (!res.ok) return;
                this.groupPlaces = await res.json();
                this.updateMarkers(true);
            } catch(e) { console.error("Error loading group hearts:", e); }
        },
        startGroupPolling() {
            if (this._groupPollTimer) return;
            // 약 15초마다 그룹 찜을 재조회해 구성원 간 변경을 준실시간 반영
            this._groupPollTimer = setInterval(() => {
                if (document.visibilityState === 'visible' && this.isGroupMode) this.loadGroupHearts();
            }, 15000);
            if (!this._onGroupFocus) {
                this._onGroupFocus = () => {
                    if (document.visibilityState === 'visible' && this.isGroupMode) this.loadGroupHearts();
                };
                document.addEventListener('visibilitychange', this._onGroupFocus);
                window.addEventListener('focus', this._onGroupFocus);
            }
        },
        stopGroupPolling() {
            if (this._groupPollTimer) {
                clearInterval(this._groupPollTimer);
                this._groupPollTimer = null;
            }
            if (this._onGroupFocus) {
                document.removeEventListener('visibilitychange', this._onGroupFocus);
                window.removeEventListener('focus', this._onGroupFocus);
                this._onGroupFocus = null;
            }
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
                this.loadUserData();
            } catch (err) {
                this.loginError = err.message;
            }
        },
        async signup() {
            this.signupError = '';
            if (!this.signupUsername || !this.signupPassword || !this.signupPasswordConfirm) {
                this.signupError = '아이디, 비밀번호, 비밀번호 확인이 모두 필요합니다.';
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
                        status: this.signupStatus
                    })
                });
                if (!res.ok) {
                    const data = await res.json().catch(() => ({}));
                    throw new Error(data.error || '회원가입에 실패했습니다.');
                }
                const data = await res.json();
                this.setCsrfToken(data.csrf_token);
                this.showSignupModal = false;
                this.signupUsername = '';
                this.signupPassword = '';
                this.signupPasswordConfirm = '';
                this.signupEmail = '';
                this.signupStatus = '';
                this.loadUserData();
            } catch (err) {
                this.signupError = err.message;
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
                this.heartedPlaces = [];
                this.groupPlaces = [];
                this.pinnedPlaces = [];
                this.updateMarkers(true);
                this.loadUserData();
            } catch (err) {
                console.error('Logout failed:', err);
            }
        },
        socialLogin(provider) {
            const nextUrl = encodeURIComponent(window.location.pathname + window.location.search);
            window.location.href = `/api/users/social-login/${provider}/?next=${nextUrl}`;
        },
        goBack() {
            if (window.history.length > 1) {
                window.history.back();
                return;
            }
            window.location.href = '/';
        },
        inferRegionFromPinnedPlaces() {
            const firstPlace = this.pinnedPlaces.find(p => p.address);
            if (!firstPlace) return '';
            const tokens = firstPlace.address.trim().split(/\s+/).filter(Boolean);
            return tokens.slice(0, 2).join(' ') || tokens[0] || '';
        },
        async socialSignup(provider) {
            if (this.authenticated) return;
            this.socialLogin(provider);
        },
        checkMobile() {
            const state = checkMobileState(this.bottomSheetHeight);
            this.isMobile = state.isMobile;
            this.bottomSheetHeight = state.bottomSheetHeight;
            this.$nextTick(() => { if (this.map) this.map.relayout(); });
        },
        startDrag(e) {
            if (e.type !== 'touchstart') e.preventDefault();
            const startY = e.touches ? e.touches[0].clientY : e.clientY;
            const startHeight = this.bottomSheetHeight;
            
            let activeLatLng = null;
            if (this.map) {
                const currentProj = this.map.getProjection();
                if (currentProj) {
                    const mapCenterPt = currentProj.pointFromCoords(this.map.getCenter());
                    mapCenterPt.y -= Math.round(startHeight / 2);
                    activeLatLng = currentProj.coordsFromPoint(mapCenterPt);
                }
            }
            
            const onDrag = (moveEvent) => {
                const currentY = moveEvent.touches ? moveEvent.touches[0].clientY : moveEvent.clientY;
                this.bottomSheetHeight = calculateNewSheetHeight(startY, currentY, startHeight);
                
                if (this.map && activeLatLng) {
                    const proj = this.map.getProjection();
                    if (proj) {
                        const containerPoint = proj.pointFromCoords(activeLatLng);
                        containerPoint.y += Math.round(this.bottomSheetHeight / 2);
                        const offsetLatLng = proj.coordsFromPoint(containerPoint);
                        this.map.setCenter(offsetLatLng);
                    }
                }
            };
            
            const endDrag = () => {
                window.removeEventListener('mousemove', onDrag);
                window.removeEventListener('mouseup', endDrag);
                window.removeEventListener('touchmove', onDrag);
                window.removeEventListener('touchend', endDrag);
            };
            
            window.addEventListener('mousemove', onDrag);
            window.addEventListener('mouseup', endDrag);
            window.addEventListener('touchmove', onDrag, { passive: false });
            window.addEventListener('touchend', endDrag);
        },
        loadKakaoMap() {
            if (typeof kakao !== 'undefined' && kakao.maps) {
                kakao.maps.load(() => this.initMap());
            } else {
                setTimeout(() => this.loadKakaoMap(), 100);
            }
        },
        initMap() {
            this.map = initKakaoMap('map', 37.5665, 126.9780, 5);
            
            kakao.maps.event.addListener(this.map, 'dragend', () => { if (this.searchQuery) this.showReSearchBtn = true; });
            kakao.maps.event.addListener(this.map, 'zoom_changed', () => { if (this.searchQuery) this.showReSearchBtn = true; });

            if (this.searchQuery) this.searchPlaces();
        },
        searchByCategory(cat) {
            this.searchCategory = cat;
            this.searchQuery = this.region ? `${this.region} ${cat}` : cat;
            this.searchInCurrentBounds();
        },
        // 카카오 키워드 검색은 한 페이지에 최대 15개만 반환한다.
        // pagination으로 다음 페이지를 끝까지(최대 3페이지=45개) 모아 더 많은 spot을 보여준다.
        runKeywordSearch(options, focusFirst) {
            if (!this.searchQuery.trim()) return;
            this.searching = true;
            this.showReSearchBtn = false;

            const ps = new kakao.maps.services.Places();
            const MAX_PAGES = 3; // 카카오 키워드 검색 한도(페이지당 15개 × 3 = 45개)
            let collected = [];

            const handle = (data, status, pagination) => {
                if (status === kakao.maps.services.Status.OK) {
                    collected = collected.concat(data.map(item => ({
                        id: 'kakao_' + item.id, name: item.place_name, address: item.road_address_name || item.address_name,
                        phone: item.phone, category: item.category_name, lattitude: item.y, longtitude: item.x, url: item.place_url
                    })));
                    // 다음 페이지가 있으면 한도까지 계속 모은다
                    if (pagination && pagination.hasNextPage && pagination.current < MAX_PAGES) {
                        pagination.nextPage();
                        return;
                    }
                    this.searching = false;
                    this.searchResults = collected;
                    this.activeTab = 'results';
                    this.updateMarkers(!focusFirst);
                    if (focusFirst && this.searchResults.length > 0) this.focusPlace(this.searchResults[0]);
                } else if (status === kakao.maps.services.Status.ZERO_RESULT) {
                    this.searching = false;
                    this.searchResults = [];
                    this.updateMarkers(true);
                    alert(options && options.useMapBounds ? '현 지도 영역 내에 검색 결과가 없습니다.' : '검색 결과가 존재하지 않습니다.');
                } else {
                    this.searching = false;
                    alert('검색 중 오류가 발생했습니다.');
                }
            };

            ps.keywordSearch(this.searchQuery, handle, options || {});
        },
        searchInCurrentBounds() {
            this.runKeywordSearch({ bounds: this.map.getBounds(), useMapBounds: true }, false);
        },
        searchPlaces() {
            this.runKeywordSearch({}, true);
        },
        async toggleHeart(place) {
            if (!this.authenticated) {
                this.showLoginModal = true;
                return;
            }
            try {
                await toggleHeartAPI(place, this.getCsrfToken());
                this.reloadFavorites();
            } catch(e) { console.error("Error toggling heart:", e); }
        },
        _samePlace(a, b) {
            if (!a || !b) return false;
            if (a.id && b.id && !String(a.id).startsWith('kakao_') && !String(b.id).startsWith('kakao_')) {
                return a.id === b.id;
            }
            return a.name === b.name && a.address === b.address;
        },
        isHearted(place) {
            // 내가 찜한 장소인지 — 그룹 모드에서는 내 기여(is_mine)만 활성으로 본다
            const mine = this.isGroupMode
                ? this.groupPlaces.filter(c => c.is_mine).map(c => c.place)
                : this.heartedPlaces.map(h => h.place);
            return mine.some(p => this._samePlace(p, place));
        },
        // 내 개인 위시리스트(내가 찜한 곳)에 있는 장소인지
        isPersonalFav(place) {
            return this.heartedPlaces.some(h => this._samePlace(h.place, place));
        },
        // 그룹이 찜한 곳에 있는 장소인지
        isGroupPlace(place) {
            return this.groupPlaces.some(c => this._samePlace(c.place, place));
        },
        // 찜한 사람 수(인기도)에 따른 색상 — 1명/2명/3명/4명+ 구분
        ownerColor(count) {
            if (count >= 4) return '#C9B6FF';
            if (count === 3) return '#8EE6CF';
            if (count === 2) return '#FFC978';
            return '#FF8FB3';
        },
        // 그룹 찜 항목의 대표 색 — 찜한 인원수(인기도) 기준 ('N명이 찜' 뱃지와 일치)
        favColor(entry) {
            const count = entry && entry.owners ? entry.owners.length : 0;
            const palette = ['#FF8FB3', '#FFC978', '#8EE6CF', '#C9B6FF'];
            return palette[Math.min(Math.max(count, 1), 4) - 1];
        },
        toggleMyFavorites() {
            this.showMyFavorites = !this.showMyFavorites;
            this.updateMarkers(true);
        },
        togglePin(place) {
            const index = this.pinnedPlaces.findIndex(p => {
                if (p.id && place.id && !String(p.id).startsWith('kakao_') && !String(place.id).startsWith('kakao_')) {
                    return p.id === place.id;
                }
                return p.name === place.name && p.address === place.address;
            });
            
            if (index > -1) this.pinnedPlaces.splice(index, 1);
            else this.pinnedPlaces.push(place);
            this.updateMarkers(true);
        },
        isPinned(place) {
            return this.pinnedPlaces.some(p => {
                if (p.id && place.id && !String(p.id).startsWith('kakao_') && !String(place.id).startsWith('kakao_')) {
                    return p.id === place.id;
                }
                return p.name === place.name && p.address === place.address;
            });
        },
        isFocused(place) {
            if (!this.focusedPlace) return false;
            if (this.focusedPlace.id && place.id && !String(this.focusedPlace.id).startsWith('kakao_') && !String(place.id).startsWith('kakao_')) {
                return this.focusedPlace.id === place.id;
            }
            return this.focusedPlace.name === place.name && this.focusedPlace.address === place.address;
        },
        getThemeLabel() {
            const themes = { 'default': '기본 추천', 'healing': '여유힐링', 'activity': '액티비티', 'culture': '예술문화' };
            return themes[this.theme] || '기본 테마';
        },
        focusPlace(place) {
            if (!this.map) return;
            this.focusedPlace = place;
            panToPlaceWithOffset(this.map, place, this.isMobile, this.bottomSheetHeight);

            // Clear existing custom overlays
            this.customOverlays.forEach(o => o.setMap(null));
            this.customOverlays = [];

            // Display new overlay
            this.showDetailOverlay(place);

            const matchPlace = (p) => {
                if (p.id && place.id && !String(p.id).startsWith('kakao_') && !String(place.id).startsWith('kakao_')) return p.id === place.id;
                return p.name === place.name && p.address === place.address;
            };

            let existsInCurrentTab = false;
            if (this.activeTab === 'results') existsInCurrentTab = this.searchResults.some(matchPlace);
            else if (this.activeTab === 'group') existsInCurrentTab = this.groupPlaces.some(c => matchPlace(c.place));
            else if (this.activeTab === 'hearts') existsInCurrentTab = this.heartedPlaces.some(h => matchPlace(h.place));
            else if (this.activeTab === 'pins') existsInCurrentTab = this.pinnedPlaces.some(matchPlace);

            if (!existsInCurrentTab) {
                if (this.searchResults.some(matchPlace)) this.activeTab = 'results';
                else if (this.isGroupMode && this.groupPlaces.some(c => matchPlace(c.place))) this.activeTab = 'group';
                else if (this.heartedPlaces.some(h => matchPlace(h.place))) this.activeTab = 'hearts';
                else if (this.pinnedPlaces.some(matchPlace)) this.activeTab = 'pins';
            }

            this.$nextTick(() => {
                setTimeout(() => {
                    const targetItem = Array.from(document.querySelectorAll('.place-item')).find(item => {
                        const titleEl = item.querySelector('.place-title');
                        const isVisible = item.offsetParent !== null;
                        return isVisible && titleEl && titleEl.textContent.trim() === place.name;
                    });
                    if (targetItem) {
                        const container = targetItem.closest('.sidebar-panel');
                        if (container) {
                            const containerRect = container.getBoundingClientRect();
                            const itemRect = targetItem.getBoundingClientRect();
                            const relativeTop = itemRect.top - containerRect.top + container.scrollTop;
                            const targetScrollTop = relativeTop - (container.clientHeight / 2) + (itemRect.height / 2);
                            container.scrollTo({
                                top: targetScrollTop,
                                behavior: 'smooth'
                            });
                        }
                    }
                }, 10);
            });
        },
        async showDetailOverlay(place) {
            // null/undefined는 "아직 평점 조회 전"을 의미하므로 그대로 보존한다 (실제 0.0점과 구분)
            const parseRating = (v) => (v === null || v === undefined || v === '') ? null : parseFloat(v);
            let ratingAvg = parseRating(place.rating_avg);
            let displayUrl = place.url || place.kakao_place_url;

            // Query DB endpoint to use cached rating or lazy cache new places
            try {
                const response = await fetch('/api/places/rating/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': this.getCsrfToken()
                    },
                    body: JSON.stringify({
                        name: place.name,
                        address: place.address,
                        category: place.category || '',
                        lattitude: place.lattitude,
                        longtitude: place.longtitude,
                        kakao_place_url: place.url || place.kakao_place_url || ''
                    })
                });
                if (response.ok) {
                    const data = await response.json();
                    ratingAvg = parseRating(data.rating_avg);
                    if (data.kakao_place_url) {
                        displayUrl = data.kakao_place_url;
                    }
                }
            } catch (e) {
                console.error("Failed to query place rating:", e);
            }

            const lat = parseFloat(place.lattitude);
            const lng = parseFloat(place.longtitude);
            const latlng = new kakao.maps.LatLng(lat, lng);

            let ratingHtml = '';
            if (ratingAvg !== null && !isNaN(ratingAvg)) {
                // 비동기 조회가 끝나 평점이 존재하는 경우 (실제 0.0점 포함) 노출
                ratingHtml = `
                    <div class="overlay-rating">
                        <span>⭐ ${ratingAvg.toFixed(1)}</span>
                    </div>
                `;
            } else {
                // 아직 평점을 가져오는 중인 경우
                ratingHtml = `
                    <div class="overlay-rating no-rating">
                        <span>평점 정보를 불러오는 중...</span>
                    </div>
                `;
            }

            const contentNode = document.createElement('div');
            contentNode.className = 'map-detail-overlay fade-in';
            contentNode.innerHTML = `
                <div class="overlay-header">
                    <span class="overlay-category">${place.category || '장소'}</span>
                    <button class="overlay-close-btn">&times;</button>
                </div>
                <h4 class="overlay-title">${place.name}</h4>
                <p class="overlay-address">${place.address}</p>
                <div class="overlay-body">
                    ${ratingHtml}
                </div>
                ${displayUrl ? `
                <div class="overlay-footer">
                    <a href="${displayUrl}" target="_blank" class="overlay-btn-reviews">카카오맵 리뷰 보기 ↗</a>
                </div>
                ` : ''}
                <div class="overlay-arrow"></div>
            `;

            const closeBtn = contentNode.querySelector('.overlay-close-btn');
            closeBtn.onclick = () => {
                overlay.setMap(null);
            };

            const overlay = new kakao.maps.CustomOverlay({
                content: contentNode,
                position: latlng,
                yAnchor: 1.2,
                zIndex: 1000
            });

            overlay.setMap(this.map);
            this.customOverlays.push(overlay);
        },
        updateMarkers(preserveBounds = false) {
            if (!this.map) return;
            
            this.markers.forEach(m => m.setMap(null));
            this.markers = [];
            
            this.customOverlays.forEach(o => o.setMap(null));
            this.customOverlays = [];
            
            const bounds = new kakao.maps.LatLngBounds();
            let hasPoints = false;
            
            this.searchResults.forEach(p => {
                const { marker, latlng } = createMarker(this.map, p, 'search', this.focusPlace);
                this.markers.push(marker);
                bounds.extend(latlng);
                hasPoints = true;
            });
            
            // 내가 찜한 곳(개인 위시리스트): 빨강 꽉 찬 하트. 토글로 숨길 수 있음.
            // 단, 그룹도 찜한 장소는 그룹 마커가 더 위에 보여야 하므로 여기서는 그리지 않는다.
            if (this.showMyFavorites) {
                this.heartedPlaces.forEach(h => {
                    if (!h.place || h.place.lattitude == null || h.place.longtitude == null) return;
                    if (this.isGroupPlace(h.place)) return; // 그룹 찜으로 위에서 표시됨
                    const { marker, latlng } = createCustomMarker(this.map, h.place,
                        { color: '#FF8FB3', filled: true, size: 30, zIndex: 100 },
                        this.focusPlace);
                    this.markers.push(marker);
                    bounds.extend(latlng);
                    hasPoints = true;
                });
            }

            // 그룹이 찜한 곳: 가장 위(최우선)에 표시해 한눈에 구분되게 한다.
            // 찜한 인원수(인기도)별 색, 내가 포함되면(is_mine) 꽉 찬 하트, 인원이 많을수록 더 위로.
            this.groupPlaces.forEach(c => {
                if (!c.place || c.place.lattitude == null || c.place.longtitude == null) return;
                const count = c.owners ? c.owners.length : 0;
                const { marker, latlng } = createCustomMarker(this.map, c.place,
                    { color: this.favColor(c), filled: c.is_mine, size: 32, zIndex: 200 + count },
                    this.focusPlace);
                this.markers.push(marker);
                bounds.extend(latlng);
                hasPoints = true;
            });

            // 오늘의 픽: 모든 마커 중 가장 위(최우선)에 표시
            this.pinnedPlaces.forEach(p => {
                const { marker } = createMarker(this.map, p, 'pin', this.focusPlace);
                marker.setZIndex(500);
                this.markers.push(marker);
            });

            if (!preserveBounds && hasPoints && this.searchResults.length > 0) {
                adjustMapBounds(this.map, bounds, this.isMobile, this.bottomSheetHeight);
            }
        },
        // ── 코스 만들기 분기/설문 ──────────────────────────────
        openBuilderModal() {
            if (!this.authenticated) { this.showLoginModal = true; return; }
            if (!this.isGroupMode && this.pinnedPlaces.length === 0) {
                alert("혼자 탐색으로 코스를 만들려면 오늘의 픽을 먼저 선택해주세요.");
                this.activeTab = 'pins';
                return;
            }
            if (!this.resolvedRegion && this.pinnedPlaces.length === 0) {
                alert("코스로 만들 장소(오늘의 픽)를 먼저 선택해주세요.");
                return;
            }
            // 설문 상태 초기화
            this.builderStep = 'choose';
            this.meetingTime = '';
            this.selectedMeals = [];
            this.addAttractionWalk = true;
            this.peopleType = '';
            this.showBuilderModal = true;
        },
        chooseAiPath() {
            this.builderStep = 'ai';
        },
        toggleMeal(value) {
            const i = this.selectedMeals.indexOf(value);
            if (i >= 0) this.selectedMeals.splice(i, 1);
            else this.selectedMeals.push(value);
        },
        // 그룹 모드: 그룹 type에서 동행 추론 / 솔로 모드: 선택값(기본 '혼자')
        resolvedPeopleType() {
            if (this.isGroupMode) {
                return GROUP_TYPE_PEOPLE[this.activeGroup && this.activeGroup.type] || '모임/단체';
            }
            return this.peopleType || '혼자';
        },
        async submitAiCourse() {
            const region = this.resolvedRegion;
            if (!this.isGroupMode && this.pinnedPlaces.length === 0) {
                alert("혼자 탐색으로 코스를 만들려면 오늘의 픽을 먼저 선택해주세요.");
                this.builderStep = 'choose';
                return;
            }
            if (!region && this.pinnedPlaces.length === 0) {
                alert("코스로 만들 장소를 먼저 선택해주세요.");
                this.builderStep = 'choose';
                return;
            }
            this.generatingCourse = true;
            this.aiLoadingIndex = 0;
            this._aiLoadingTimer = setInterval(() => {
                this.aiLoadingIndex = (this.aiLoadingIndex + 1) % this.aiLoadingMessages.length;
            }, 1500);

            const requestBody = {
                region: region,
                meeting_time: this.meetingTime,
                meals: this.selectedMeals,
                categories: this.addAttractionWalk ? ['명소', '산책'] : [],
                people_type: this.resolvedPeopleType(),
                group_id: this.isGroupMode ? (this.activeGroup && this.activeGroup.id) : null,
                liked_places: this.pinnedPlaces   // 오늘의 픽 = 최우선 후보
            };

            try {
                const data = await generateCourseAPI(requestBody, this.getCsrfToken());
                window.location.href = `/courses/${data.course_id}/`;
            } catch (e) {
                alert("AI 코스 생성에 실패했습니다. 다른 조건으로 다시 시도해 주세요.");
                console.error(e);
            } finally {
                this.generatingCourse = false;
                if (this._aiLoadingTimer) { clearInterval(this._aiLoadingTimer); this._aiLoadingTimer = null; }
            }
        },
        async startManualPath() {
            if (!this.authenticated) { this.showLoginModal = true; return; }
            if (!this.isGroupMode && this.pinnedPlaces.length === 0) {
                alert("혼자 탐색으로 코스를 만들려면 오늘의 픽을 먼저 선택해주세요.");
                return;
            }
            this.generatingCourse = true;
            try {
                const res = await fetch('/api/courses/draft/', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': this.getCsrfToken() },
                    body: JSON.stringify({
                        group_id: this.isGroupMode ? (this.activeGroup && this.activeGroup.id) : null,
                        places: this.pinnedPlaces   // 오늘의 픽을 서버에 즉시 영속화 (세션-only 소실 방지)
                    })
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) throw new Error(data.error || '코스 생성에 실패했습니다.');
                window.location.href = `/courses/${data.course_id}/?edit=1`;
            } catch (e) {
                alert(e.message || '코스 생성에 실패했습니다.');
                console.error(e);
                this.generatingCourse = false;
            }
        },
        async generateCourse() {
            if (this.courseIdForAdd) {
                await this.addPinnedPlacesToCourse();
                return;
            }
            const selectedRegion = this.region || this.inferRegionFromPinnedPlaces();
            if (!this.isGroupMode && this.pinnedPlaces.length === 0) {
                alert("혼자 탐색으로 코스를 만들려면 오늘의 픽을 먼저 선택해주세요.");
                return;
            }
            if (!selectedRegion && this.pinnedPlaces.length === 0) {
                alert("코스로 만들 장소를 먼저 선택해주세요.");
                return;
            }
            this.generating = true;
            
            const requestBody = {
                region: selectedRegion,
                theme: this.theme,
                is_public: false
            };
            if (this.pinnedPlaces.length > 0) requestBody.liked_places = this.pinnedPlaces;
            
            try {
                const data = await generateCourseAPI(requestBody, this.getCsrfToken());
                window.location.href = `/courses/${data.course_id}/`;
            } catch(e) {
                alert("코스 생성에 실패했습니다.");
                console.error(e);
            } finally {
                this.generating = false;
            }
        },
        async addPinnedPlacesToCourse() {
            if (this.pinnedPlaces.length === 0) {
                alert("추가할 장소를 먼저 선택해주세요.");
                return;
            }

            this.generating = true;
            try {
                const courseRes = await fetch(`/api/courses/${this.courseIdForAdd}/`);
                if (!courseRes.ok) throw new Error("코스 정보를 불러오지 못했습니다.");
                const courseData = await courseRes.json();
                const existingPlaces = (courseData.details || []).map(d => d.place);
                const mergedPlaces = [...existingPlaces];

                this.pinnedPlaces.forEach(place => {
                    const exists = mergedPlaces.some(existing => {
                        if (existing.id && place.id && !String(place.id).startsWith('kakao_')) {
                            return existing.id === place.id;
                        }
                        return existing.name === place.name && existing.address === place.address;
                    });
                    if (!exists) mergedPlaces.push(place);
                });

                const updateRes = await fetch(`/api/courses/${this.courseIdForAdd}/update/`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': this.getCsrfToken()
                    },
                    body: JSON.stringify({ places: mergedPlaces })
                });
                if (!updateRes.ok) throw new Error("장소 추가에 실패했습니다.");
                window.location.href = `/courses/${this.courseIdForAdd}/`;
            } catch (e) {
                alert("장소 추가에 실패했습니다.");
                console.error(e);
            } finally {
                this.generating = false;
            }
        }
    }
}).mount('#app');
