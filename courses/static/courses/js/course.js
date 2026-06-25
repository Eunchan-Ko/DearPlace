const { createApp } = Vue;

function escapeHtml(text) {
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function createBubbleSvg(text) {
    // Estimate text width
    let textWidth = 0;
    for (let i = 0; i < text.length; i++) {
        const code = text.charCodeAt(i);
        if (code >= 0 && code <= 128) {
            textWidth += 8.5;
        } else {
            textWidth += 14.5;
        }
    }
    const W = Math.max(50, textWidth + 28); // Width of bubble content
    const H = 34; // Height of bubble
    const svgW = W + 16;
    const svgH = 54;
    const Cx = svgW / 2;
    
    const svg = `
<svg xmlns="http://www.w3.org/2000/svg" width="${svgW}" height="${svgH}" viewBox="0 0 ${svgW} ${svgH}">
  <defs>
    <filter id="bubble-shadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#e86f86" flood-opacity="0.28"/>
    </filter>
  </defs>
  <path d="M ${Cx} 4 L ${W - 9} 4 A 17 17 0 0 1 ${W + 8} 21 A 17 17 0 0 1 ${W - 9} 38 L ${Cx + 8} 38 L ${Cx} 46 L ${Cx - 8} 38 L 25 38 A 17 17 0 0 1 8 21 A 17 17 0 0 1 25 4 Z" fill="#e86f86" stroke="#ffffff" stroke-width="2" filter="url(#bubble-shadow)"/>
  <text x="${Cx}" y="22" fill="#ffffff" font-size="13.6" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-weight="800" text-anchor="middle" dominant-baseline="middle">${escapeHtml(text)}</text>
</svg>
`.trim();
    
    return {
        src: 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg),
        width: svgW,
        height: svgH,
        anchorX: Cx,
        anchorY: 46
    };
}

createApp({
    compilerOptions: {
        delimiters: ['[[', ']]']
    },
    computed: {
        showReviewSection() {
            const params = new URLSearchParams(window.location.search);
            return params.get('view') === '1' && Boolean(this.course && this.course.is_public);
        }
    },
    data() {
        return {
            user: null,
            authenticated: false,
            invitationCount: 0,
            needsNickname: false,
            showNicknameModal: false,
            nicknameSetup: '',
            nicknameSetupError: '',
            savingNickname: false,
            showLoginModal: false,
            loginUsername: '',
            loginPassword: '',
            loginError: '',
            csrfToken: '',
            showSignupModal: false,
            signupUsername: '',
            signupPassword: '',
            signupPasswordConfirm: '',
            signupEmail: '',
            signupStatus: '',
            signupError: '',
            
            courseId: null,
            course: null,
            sortedDetails: [],
            focusedIndex: 0,
            isModified: false,
            canEditCourse: false,
            isPublicCourse: false,
            saving: false,

            // AI 다음 장소 추천
            recommending: false,
            nextSuggestions: [],
            nextCategory: '',  // '' = 자동(다양성), 그 외 = 해당 종류로 추천
            nextCategoryOptions: ['카페', '명소', '맛집', '전시', '디저트', '바/술집'],
            // 저장 결과 모달
            showPublicSaveModal: false,
            showSaveResultModal: false,
            saveResultTitle: '',
            saveResultMessage: '',
            saveResultOk: true,
            
            // Reviews form
            reviewRating: 5,
            reviewContent: '',
            reviewAnonymous: false,
            submittingReview: false,
            reviews: [],
            
            // Map objects
            map: null,
            markers: [],
            polylines: [],
            customOverlays: [],

            // Drag reorder
            draggedIndex: null,
            dragOverIndex: null,
            dragMoved: false,
            touchStartY: 0
        };
    },
    mounted() {
        // Parse courseId from URL path /courses/<id>/
        const paths = window.location.pathname.split('/');
        this.courseId = paths[2] || paths[paths.length - 2];
        this.handleSocialLoginError(new URLSearchParams(window.location.search));
        
        this.fetchCurrentUser();
        this.fetchCourse();
        this.trackCourseView();

        this.loadKakaoMap();
        
        window.addEventListener('resize', this.handleResize);
    },
    beforeUnmount() {
        window.removeEventListener('resize', this.handleResize);
    },
    methods: {
        handleResize() {
            if (this.map) {
                this.map.relayout();
            }
        },
        loadKakaoMap() {
            if (typeof kakao !== 'undefined' && kakao.maps) {
                kakao.maps.load(() => {
                    this.initMap();
                });
            } else {
                setTimeout(() => {
                    this.loadKakaoMap();
                }, 100);
            }
        },
        fetchCurrentUser() {
            fetch('/api/users/current/')
                .then(res => res.json())
                .then(data => {
                    this.user = data.user;
                    this.authenticated = data.authenticated;
                    this.needsNickname = Boolean(data.needs_nickname);
                    this.showNicknameModal = this.authenticated && this.needsNickname;
                    if (this.authenticated) this.fetchInvitationCount();
                    else this.invitationCount = 0;
                })
                .catch(err => console.error("Error fetching user:", err));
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
        fetchInvitationCount() {
            fetch('/api/groups/invitations/')
                .then(res => res.ok ? res.json() : { invitations: [] })
                .then(data => { this.invitationCount = (data.invitations || []).length; })
                .catch(err => console.error("Error fetching invitations:", err));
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
        fetchCourse() {
            fetch(`/api/courses/${this.courseId}/`)
                .then(res => res.json())
                .then(data => {
                    this.course = data;
                    this.sortedDetails = JSON.parse(JSON.stringify(data.details));
                    this.reviews = data.reviews || [];
                    const params = new URLSearchParams(window.location.search);
                    this.canEditCourse = params.get('view') === '1'
                        ? false
                        : (Boolean(data.can_edit) || params.get('edit') === '1');
                    this.isPublicCourse = Boolean(data.is_public);
                    this.isModified = false;
                    this.$nextTick(() => {
                        if (!this.map) {
                            this.initMap();
                        } else {
                            this.updateMap();
                        }
                    });
                })
                .catch(err => console.error("Error fetching course:", err));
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
                this.fetchCurrentUser();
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
                this.fetchCurrentUser();
            } catch (err) {
                console.error('Logout failed:', err);
            }
        },
        socialLogin(provider) {
            const nextUrl = encodeURIComponent(window.location.pathname + window.location.search);
            window.location.href = `/api/users/social-login/${provider}/?next=${nextUrl}`;
        },
        initMap() {
            if (typeof kakao === 'undefined' || !kakao.maps) {
                return;
            }
            const container = document.getElementById('map');
            if (!container) {
                return;
            }
            const options = {
                center: new kakao.maps.LatLng(37.5665, 126.9780),
                level: 5
            };
            this.map = new kakao.maps.Map(container, options);
            this.updateMap();
        },
        updateMap() {
            if (!this.map || this.sortedDetails.length === 0) return;
            
            // Clear old items
            this.markers.forEach(m => m.setMap(null));
            this.markers = [];
            this.polylines.forEach(p => p.setMap(null));
            this.polylines = [];
            this.customOverlays.forEach(o => o.setMap(null));
            this.customOverlays = [];
            
            const bounds = new kakao.maps.LatLngBounds();
            const linePath = [];
            
            this.sortedDetails.forEach((detail, idx) => {
                const lat = parseFloat(detail.place.lattitude);
                const lng = parseFloat(detail.place.longtitude);
                const latlng = new kakao.maps.LatLng(lat, lng);
                
                linePath.push(latlng);
                bounds.extend(latlng);
                
                const text = `${idx + 1}. ${detail.place.name}`;
                const bubble = createBubbleSvg(text);
                
                const imageSrc = bubble.src;
                const imageSize = new kakao.maps.Size(bubble.width, bubble.height);
                const imageOption = { offset: new kakao.maps.Point(bubble.anchorX, bubble.anchorY) };
                
                const markerImage = new kakao.maps.MarkerImage(imageSrc, imageSize, imageOption);
                
                const marker = new kakao.maps.Marker({
                    map: this.map,
                    position: latlng,
                    title: detail.place.name,
                    image: markerImage
                });
                
                this.markers.push(marker);
                
                kakao.maps.event.addListener(marker, 'click', () => {
                    this.focusedIndex = idx;
                    this.openKakaoPlace(detail.place);
                });
            });
            
            // Draw connecting path polyline
            if (linePath.length > 1) {
                const polyline = new kakao.maps.Polyline({
                    path: linePath,
                    strokeWeight: 5,
                    strokeColor: '#f06f8c',
                    strokeOpacity: 0.68,
                    strokeStyle: 'shortdash'
                });

                polyline.setMap(this.map);
                this.polylines.push(polyline);
            }

            this.map.setBounds(bounds);
        },
        focusStage(idx, place) {
            this.focusedIndex = idx;
            if (!this.map) return;
            const lat = parseFloat(place.lattitude);
            const lng = parseFloat(place.longtitude);
            this.map.panTo(new kakao.maps.LatLng(lat, lng));
        },
        handleStageClick(place) {
            if (this.dragMoved) {
                this.dragMoved = false;
                return;
            }
            this.openKakaoPlace(place);
        },
        openKakaoPlace(place) {
            if (!place) return;
            if (place.kakao_place_url) {
                window.open(place.kakao_place_url, '_blank', 'noopener');
                return;
            }
            const query = encodeURIComponent(`${place.name || ''} ${place.address || ''}`.trim());
            if (query) {
                window.open(`https://map.kakao.com/?q=${query}`, '_blank', 'noopener');
            }
        },
        // 두 좌표 간 직선거리(m). 백엔드 haversine과 동일 기준.
        _haversineMeters(lat1, lon1, lat2, lon2) {
            const R = 6371000, toRad = d => d * Math.PI / 180;
            const dLat = toRad(lat2 - lat1), dLon = toRad(lon2 - lon1);
            const a = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
            return 2 * R * Math.asin(Math.sqrt(a));
        },
        // 동선 편집(추가/이동/삭제) 직후 연속 장소 간 도보 시간을 즉시 재계산해 표시한다.
        // (백엔드: 도보 4km/h, 최소 3분. 저장 시 서버가 동일 기준으로 다시 계산)
        recomputeTravelTimes() {
            let prev = null;
            this.sortedDetails.forEach(d => {
                const p = d.place;
                let t = 0;
                if (prev && p && prev.lattitude != null && prev.longtitude != null
                    && p.lattitude != null && p.longtitude != null) {
                    const m = this._haversineMeters(
                        parseFloat(prev.lattitude), parseFloat(prev.longtitude),
                        parseFloat(p.lattitude), parseFloat(p.longtitude));
                    t = Math.max(3, Math.floor(m / 1.11 / 60));  // 백엔드 int()와 동일 기준
                }
                d.travel_time_from_prev = t;
                prev = p;
            });
        },
        moveUp(idx) {
            if (idx === 0) return;
            const temp = this.sortedDetails[idx];
            this.sortedDetails[idx] = this.sortedDetails[idx - 1];
            this.sortedDetails[idx - 1] = temp;

            this.recomputeTravelTimes();
            this.isModified = true;
            this.updateMap();
        },
        moveDown(idx) {
            if (idx === this.sortedDetails.length - 1) return;
            const temp = this.sortedDetails[idx];
            this.sortedDetails[idx] = this.sortedDetails[idx + 1];
            this.sortedDetails[idx + 1] = temp;

            this.recomputeTravelTimes();
            this.isModified = true;
            this.updateMap();
        },
        reorderStage(fromIdx, toIdx) {
            if (fromIdx === null || toIdx === null || fromIdx === toIdx) return;
            if (fromIdx < 0 || toIdx < 0 || fromIdx >= this.sortedDetails.length || toIdx >= this.sortedDetails.length) return;
            const [moved] = this.sortedDetails.splice(fromIdx, 1);
            this.sortedDetails.splice(toIdx, 0, moved);
            this.focusedIndex = toIdx;
            this.recomputeTravelTimes();
            this.isModified = true;
            this.updateMap();
        },
        startStageDrag(idx, event) {
            if (!this.canEditCourse) return;
            this.draggedIndex = idx;
            this.dragOverIndex = idx;
            this.dragMoved = false;
            if (event.dataTransfer) {
                event.dataTransfer.effectAllowed = 'move';
                event.dataTransfer.setData('text/plain', String(idx));
            }
        },
        overStageDrag(idx) {
            if (this.draggedIndex === null) return;
            this.dragOverIndex = idx;
            if (idx !== this.draggedIndex) this.dragMoved = true;
        },
        dropStage(idx) {
            this.reorderStage(this.draggedIndex, idx);
            this.endStageDrag();
        },
        endStageDrag() {
            this.draggedIndex = null;
            this.dragOverIndex = null;
            setTimeout(() => { this.dragMoved = false; }, 180);
        },
        startStageTouch(idx, event) {
            if (!this.canEditCourse) return;
            this.draggedIndex = idx;
            this.dragOverIndex = idx;
            this.dragMoved = false;
            this.touchStartY = event.touches && event.touches.length ? event.touches[0].clientY : 0;
        },
        moveStageTouch(event) {
            if (this.draggedIndex === null || !event.touches || !event.touches.length) return;
            const touch = event.touches[0];
            if (Math.abs(touch.clientY - this.touchStartY) > 8) this.dragMoved = true;
            const target = document.elementFromPoint(touch.clientX, touch.clientY);
            const card = target ? target.closest('.timeline-stage-card') : null;
            if (!card) return;
            const cards = Array.from(document.querySelectorAll('.timeline-stage-card'));
            const idx = cards.indexOf(card);
            if (idx >= 0) this.dragOverIndex = idx;
        },
        endStageTouch() {
            if (this.draggedIndex !== null && this.dragOverIndex !== null) {
                this.reorderStage(this.draggedIndex, this.dragOverIndex);
            }
            this.endStageDrag();
        },
        deleteStage(idx) {
            if (this.sortedDetails.length <= 1) {
                alert("코스에는 최소 1개의 장소가 필요합니다.");
                return;
            }
            this.sortedDetails.splice(idx, 1);
            this.recomputeTravelTimes();
            this.isModified = true;
            this.updateMap();
        },
        // 첫 장소 주소에서 지역(앞 2토큰)을 추론한다
        inferRegion() {
            const first = this.sortedDetails[0] && this.sortedDetails[0].place;
            if (!first || !first.address) return '';
            const tokens = first.address.trim().split(/\s+/).filter(Boolean);
            return tokens.slice(0, 2).join(' ') || tokens[0] || '';
        },
        // 종류 칩 선택(같은 칩 다시 누르면 자동으로 해제) 후 다시 추천
        pickNextCategory(cat) {
            this.nextCategory = (this.nextCategory === cat) ? '' : cat;
            this.recommendNext();
        },
        // AI에게 현재 동선에 어울리는 다음 장소 후보를 요청한다
        async recommendNext() {
            if (this.recommending) return;
            this.recommending = true;
            this.nextSuggestions = [];
            try {
                // CourseSerializer는 group을 FK id(정수) 또는 객체로 줄 수 있으므로 둘 다 처리
                const g = this.course && this.course.group;
                const groupId = g && typeof g === 'object' ? g.id : (g || null);
                const res = await fetch('/api/courses/recommend-next/', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': this.getCsrfToken() },
                    body: JSON.stringify({
                        places: this.sortedDetails.map(d => d.place),
                        region: this.inferRegion(),
                        category: this.nextCategory,
                        group_id: groupId
                    })
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) throw new Error(data.error || '추천을 불러오지 못했습니다.');
                this.nextSuggestions = data.candidates || [];
                if (this.nextSuggestions.length === 0) alert('추천할 만한 다음 장소를 찾지 못했어요.');
            } catch (err) {
                alert(err.message || '추천을 불러오지 못했습니다.');
                console.error(err);
            } finally {
                this.recommending = false;
            }
        },
        // 추천 후보를 코스 끝에 추가한다
        addSuggestedPlace(place) {
            if (!place) return;
            const exists = this.sortedDetails.some(d => {
                if (d.place.id && place.id) return d.place.id === place.id;
                return d.place.name === place.name && d.place.address === place.address;
            });
            if (!exists) {
                this.sortedDetails.push({ place: place, travel_time_from_prev: 0 });
                this.recomputeTravelTimes();
                this.isModified = true;
                this.updateMap();
            }
            this.nextSuggestions = this.nextSuggestions.filter(s => s.place.id !== place.id);
        },
        openPublicSaveModal() {
            this.showPublicSaveModal = true;
        },
        confirmSaveCourse(makePublic) {
            this.showPublicSaveModal = false;
            this.isPublicCourse = Boolean(makePublic);
            this.saveCourseEdits();
        },
        saveCourseEdits() {
            this.saving = true;
            // place 전체 dict를 보내 새로 추가된 카카오 장소도 백엔드에서 안전하게 해석되도록 한다
            const placesPayload = this.sortedDetails.map(d => d.place);

            fetch(`/api/courses/${this.courseId}/update/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({
                    places: placesPayload,
                    is_public: this.isPublicCourse
                })
            })
            .then(res => {
                if (res.ok) return res.json();
                throw new Error("저장 실패");
            })
            .then(data => {
                this.course = data.course;
                this.sortedDetails = JSON.parse(JSON.stringify(data.course.details));
                this.isPublicCourse = Boolean(data.course.is_public);
                this.isModified = false;
                this.updateMap();
                this.saveResultOk = true;
                this.saveResultTitle = '동선 저장 완료';
                this.saveResultMessage = '변경한 코스 동선이 저장되었습니다.';
                this.showSaveResultModal = true;
            })
            .catch(err => {
                this.saveResultOk = false;
                this.saveResultTitle = '저장 실패';
                this.saveResultMessage = '저장하는 동안 문제가 발생했습니다. 잠시 후 다시 시도해주세요.';
                this.showSaveResultModal = true;
                console.error(err);
            })
            .finally(() => {
                this.saving = false;
            });
        },
        async cloneForEdit() {
            if (!this.authenticated) {
                this.showLoginModal = true;
                return;
            }
            this.saving = true;
            try {
                const res = await fetch(`/api/courses/${this.courseId}/clone/`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': this.getCsrfToken()
                    },
                    body: JSON.stringify({})
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) throw new Error(data.error || "코스 복사에 실패했습니다.");
                window.location.href = `/courses/${data.id}/?edit=1`;
            } catch (err) {
                alert(err.message);
                console.error(err);
            } finally {
                this.saving = false;
            }
        },
        submitReview() {
            if (!this.authenticated) {
                this.showLoginModal = true;
                return;
            }
            if (!this.reviewContent.trim()) return;
            this.submittingReview = true;
            
            fetch('/api/courses/review/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({
                    course_id: this.courseId,
                    rating: this.reviewRating,
                    content: this.reviewContent,
                    is_anonymous: this.reviewAnonymous
                })
            })
            .then(res => {
                if (res.ok) return res.json();
                throw new Error("리뷰 등록 실패");
            })
            .then(newReview => {
                this.reviews.unshift(newReview);
                this.reviewContent = '';
                this.reviewRating = 5;
                this.fetchCurrentUser(); // Update points counter
                alert("후기가 등록되었습니다! 1포인트가 적립되었습니다.");
            })
            .catch(err => {
                alert("후기 등록에 실패했습니다.");
                console.error(err);
            })
            .finally(() => {
                this.submittingReview = false;
            });
        },
        goBack() {
            if (this.isModified) {
                if (!confirm("저장하지 않은 동선 변경사항이 있습니다. 나가시겠습니까?")) {
                    return;
                }
            }
            window.location.href = `/search/?region=${encodeURIComponent(this.course.llm_title.split(' ')[0])}&theme=${this.course.theme ? this.course.theme.name : 'default'}`;
        },
        goToPlaceSearchForAdd() {
            if (this.isModified) {
                if (!confirm("저장하지 않은 동선 변경사항이 있습니다. 장소를 추가하러 이동하시겠습니까?")) {
                    return;
                }
            }
            const firstPlace = this.sortedDetails[0] && this.sortedDetails[0].place;
            const region = firstPlace && firstPlace.address
                ? firstPlace.address.split(/\s+/).slice(0, 2).join(' ')
                : (this.course.llm_title || '').split(' ')[0];
            const params = new URLSearchParams({
                course_id: this.courseId,
                mode: 'add',
                region: region || '',
                theme: this.course.theme ? this.course.theme.name : 'default'
            });
            window.location.href = `/search/?${params.toString()}`;
        },
        toggleCourseLike() {
            if (!this.authenticated) {
                this.showLoginModal = true;
                return;
            }
            if (!this.course) return;
            fetch(`/api/courses/${this.course.id}/like/`, {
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
                this.course.is_liked = data.is_liked;
                this.course.like_count = data.like_count;
            })
            .catch(err => {
                alert(err.message || "좋아요 처리에 실패했습니다.");
                console.error(err);
            });
        },
        trackCourseView() {
            // 코스 상세 진입을 '구경 기록'으로 남긴다(추천 신호). 비로그인은 서버에서 무시됨.
            if (!this.courseId) return;
            fetch(`/api/courses/${this.courseId}/track-view/`, {
                method: 'POST',
                headers: { 'X-CSRFToken': this.getCsrfToken() }
            }).catch(() => {});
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
