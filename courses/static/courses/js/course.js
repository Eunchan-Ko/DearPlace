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
      <feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#4a9acd" flood-opacity="0.35"/>
    </filter>
  </defs>
  <path d="M ${Cx} 4 L ${W - 9} 4 A 17 17 0 0 1 ${W + 8} 21 A 17 17 0 0 1 ${W - 9} 38 L ${Cx + 8} 38 L ${Cx} 46 L ${Cx - 8} 38 L 25 38 A 17 17 0 0 1 8 21 A 17 17 0 0 1 25 4 Z" fill="#4a9acd" stroke="#ffffff" stroke-width="2" filter="url(#bubble-shadow)"/>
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
    data() {
        return {
            user: null,
            authenticated: false,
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
            saving: false,
            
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
            customOverlays: []
        };
    },
    mounted() {
        // Parse courseId from URL path /courses/<id>/
        const paths = window.location.pathname.split('/');
        this.courseId = paths[2] || paths[paths.length - 2];
        this.handleSocialLoginError(new URLSearchParams(window.location.search));
        
        this.fetchCurrentUser();
        this.fetchCourse();
        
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
        fetchCourse() {
            fetch(`/api/courses/${this.courseId}/`)
                .then(res => res.json())
                .then(data => {
                    this.course = data;
                    this.sortedDetails = JSON.parse(JSON.stringify(data.details));
                    this.reviews = data.reviews || [];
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
                    this.focusStage(idx, detail.place);
                });
            });
            
            // Draw connecting path polyline
            const polyline = new kakao.maps.Polyline({
                path: linePath,
                strokeWeight: 6,
                strokeColor: '#4a9acd',
                strokeOpacity: 0.85,
                strokeStyle: 'solid'
            });
            
            polyline.setMap(this.map);
            this.polylines.push(polyline);
            
            this.map.setBounds(bounds);
        },
        focusStage(idx, place) {
            this.focusedIndex = idx;
            if (!this.map) return;
            const lat = parseFloat(place.lattitude);
            const lng = parseFloat(place.longtitude);
            this.map.panTo(new kakao.maps.LatLng(lat, lng));
        },
        moveUp(idx) {
            if (idx === 0) return;
            const temp = this.sortedDetails[idx];
            this.sortedDetails[idx] = this.sortedDetails[idx - 1];
            this.sortedDetails[idx - 1] = temp;
            
            this.isModified = true;
            this.updateMap();
        },
        moveDown(idx) {
            if (idx === this.sortedDetails.length - 1) return;
            const temp = this.sortedDetails[idx];
            this.sortedDetails[idx] = this.sortedDetails[idx + 1];
            this.sortedDetails[idx + 1] = temp;
            
            this.isModified = true;
            this.updateMap();
        },
        deleteStage(idx) {
            if (this.sortedDetails.length <= 2) {
                alert("코스를 구성하기 위해 최소 2개의 장소가 필요합니다.");
                return;
            }
            this.sortedDetails.splice(idx, 1);
            this.isModified = true;
            this.updateMap();
        },
        saveCourseEdits() {
            this.saving = true;
            const placesPayload = this.sortedDetails.map(d => d.place.id);
            
            fetch(`/api/courses/${this.courseId}/update/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({ places: placesPayload })
            })
            .then(res => {
                if (res.ok) return res.json();
                throw new Error("저장 실패");
            })
            .then(data => {
                this.course = data.course;
                this.sortedDetails = JSON.parse(JSON.stringify(data.course.details));
                this.isModified = false;
                this.updateMap();
                alert("동선 변경사항이 성공적으로 저장되었습니다!");
            })
            .catch(err => {
                alert("저장하는 동안 문제가 발생했습니다.");
                console.error(err);
            })
            .finally(() => {
                this.saving = false;
            });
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
