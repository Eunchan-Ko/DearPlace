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
            'data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%234A9ACD" width="32" height="32"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>',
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
            return Boolean(this.region) || this.pinnedPlaces.length > 0;
        },
        canGenerateCourse() {
            if (this.courseIdForAdd) return this.pinnedPlaces.length > 0;
            return Boolean(this.region) || this.pinnedPlaces.length > 0;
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
            groupPlaces: [], showGroupPlaces: true,
            categories: ['음식점', '카페', '요리주점', '전시', '액티비티'], searchCategory: '', showReSearchBtn: false,
            map: null, markers: [], customOverlays: [], generating: false,
            isMobile: false, bottomSheetHeight: 0,
            needsNickname: false, showNicknameModal: false,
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
    },
    methods: {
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
                this.needsNickname = Boolean(data.needs_nickname);
                this.showNicknameModal = this.authenticated && this.needsNickname;
                if (this.authenticated) {
                    this.loadHearts();
                    this.loadGroupHearts();
                } else {
                    this.heartedPlaces = [];
                    this.groupPlaces = [];
                    this.updateMarkers(true);
                }
            } catch(e) { console.error("Error loading user data:", e); }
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
                const data = await fetchHearts();
                this.heartedPlaces = data;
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
        toggleGroupPlaces() {
            this.showGroupPlaces = !this.showGroupPlaces;
            this.updateMarkers(true);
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
        searchInCurrentBounds() {
            if (!this.searchQuery.trim()) return;
            this.searching = true;
            this.showReSearchBtn = false;
            
            const ps = new kakao.maps.services.Places();
            const bounds = this.map.getBounds();
            
            ps.keywordSearch(this.searchQuery, (data, status) => {
                this.searching = false;
                if (status === kakao.maps.services.Status.OK) {
                    this.searchResults = data.map(item => ({
                        id: 'kakao_' + item.id, name: item.place_name, address: item.road_address_name || item.address_name,
                        phone: item.phone, category: item.category_name, lattitude: item.y, longtitude: item.x, url: item.place_url
                    }));
                    this.activeTab = 'results';
                    this.updateMarkers(true);
                } else if (status === kakao.maps.services.Status.ZERO_RESULT) {
                    alert('현 지도 영역 내에 검색 결과가 없습니다.');
                    this.searchResults = [];
                    this.updateMarkers(true);
                } else {
                    alert('검색 중 오류가 발생했습니다.');
                }
            }, { bounds: bounds, useMapBounds: true });
        },
        searchPlaces() {
            if (!this.searchQuery.trim()) return;
            this.searching = true;
            this.showReSearchBtn = false;
            
            const ps = new kakao.maps.services.Places();
            
            ps.keywordSearch(this.searchQuery, (data, status) => {
                this.searching = false;
                if (status === kakao.maps.services.Status.OK) {
                    this.searchResults = data.map(item => ({
                        id: 'kakao_' + item.id, name: item.place_name, address: item.road_address_name || item.address_name,
                        phone: item.phone, category: item.category_name, lattitude: item.y, longtitude: item.x, url: item.place_url
                    }));
                    this.activeTab = 'results';
                    this.updateMarkers();
                    if (this.searchResults.length > 0) this.focusPlace(this.searchResults[0]);
                } else if (status === kakao.maps.services.Status.ZERO_RESULT) {
                    alert('검색 결과가 존재하지 않습니다.');
                    this.searchResults = [];
                    this.updateMarkers();
                } else {
                    alert('검색 중 오류가 발생했습니다.');
                }
            });
        },
        async toggleHeart(place) {
            if (!this.authenticated) {
                this.showLoginModal = true;
                return;
            }
            try {
                await toggleHeartAPI(place, this.getCsrfToken());
                this.loadHearts();
            } catch(e) { console.error("Error toggling heart:", e); }
        },
        isHearted(place) {
            if (place.id && !String(place.id).startsWith('kakao_')) {
                return this.heartedPlaces.some(h => h.place.id === place.id);
            }
            return this.heartedPlaces.some(h => h.place.name === place.name && h.place.address === place.address);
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
            else if (this.activeTab === 'hearts') existsInCurrentTab = this.heartedPlaces.some(h => matchPlace(h.place));
            else if (this.activeTab === 'pins') existsInCurrentTab = this.pinnedPlaces.some(matchPlace);

            if (!existsInCurrentTab) {
                if (this.searchResults.some(matchPlace)) this.activeTab = 'results';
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
            
            this.heartedPlaces.forEach(h => {
                const { marker, latlng } = createMarker(this.map, h.place, 'heart', this.focusPlace);
                this.markers.push(marker);
                bounds.extend(latlng);
                hasPoints = true;
            });
            
            if (this.showGroupPlaces) {
                this.groupPlaces.forEach(c => {
                    if (!c.place || c.place.lattitude == null || c.place.longtitude == null) return;
                    const { marker, latlng } = createMarker(this.map, c.place, 'group', this.focusPlace);
                    this.markers.push(marker);
                    bounds.extend(latlng);
                    hasPoints = true;
                });
            }

            this.pinnedPlaces.forEach(p => {
                const { marker } = createMarker(this.map, p, 'pin', this.focusPlace);
                this.markers.push(marker);
            });

            if (!preserveBounds && hasPoints && this.searchResults.length > 0) {
                adjustMapBounds(this.map, bounds, this.isMobile, this.bottomSheetHeight);
            }
        },
        async generateCourse() {
            if (this.courseIdForAdd) {
                await this.addPinnedPlacesToCourse();
                return;
            }
            const selectedRegion = this.region || this.inferRegionFromPinnedPlaces();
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
