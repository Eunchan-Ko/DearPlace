const { createApp } = Vue;

createApp({
    compilerOptions: {
        delimiters: ['[[', ']]']
    },
    computed: {
        sidebarStyle() {
            if (this.isMobile && this.bottomSheetHeight > 0) {
                return {
                    height: `${this.bottomSheetHeight}px`
                };
            }
            return {};
        }
    },
    data() {
        return {
            user: null,
            selectedUser: '',
            usersList: [],
            
            region: '',
            theme: 'default',
            searchQuery: '',
            searching: false,
            activeTab: 'results',
            
            searchResults: [],
            heartedPlaces: [],
            focusedPlace: null,
            pinnedPlaces: [],
            
            categories: ['음식점', '카페', '요리주점', '전시', '액티비티'],
            searchCategory: '',
            showReSearchBtn: false,
            
            // Map related
            map: null,
            markers: [],
            customOverlays: [],
            generating: false,
            
            // Mobile layout related
            isMobile: false,
            bottomSheetHeight: 0
        };
    },
    mounted() {
        // Parse region and theme from query string
        const urlParams = new URLSearchParams(window.location.search);
        this.region = urlParams.get('region') || '';
        this.theme = urlParams.get('theme') || 'default';
        this.searchQuery = this.region ? `${this.region} 맛집` : '';
        
        this.checkMobile();
        window.addEventListener('resize', this.checkMobile);
        
        this.fetchCurrentUser();
        
        // Initialize Kakao Map
        this.loadKakaoMap();
    },
    beforeUnmount() {
        window.removeEventListener('resize', this.checkMobile);
    },
    methods: {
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
        checkMobile() {
            this.isMobile = window.innerWidth < 1024;
            if (!this.isMobile) {
                this.bottomSheetHeight = 0;
            } else if (this.bottomSheetHeight === 0) {
                this.bottomSheetHeight = Math.round(window.innerHeight * 0.45);
            }
            this.$nextTick(() => {
                if (this.map) {
                    this.map.relayout();
                }
            });
        },
        startDrag(e) {
            if (e.type !== 'touchstart') {
                e.preventDefault();
            }
            
            const startY = e.touches ? e.touches[0].clientY : e.clientY;
            const startHeight = this.bottomSheetHeight;
            
            // Record the geographic coordinate of the current visible center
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
                const deltaY = startY - currentY;
                const minHeight = 120;
                const maxHeight = Math.round(window.innerHeight * 0.85);
                const newHeight = Math.max(minHeight, Math.min(maxHeight, startHeight + deltaY));
                
                this.bottomSheetHeight = newHeight;
                
                // Maintain the visible center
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
        panToPlaceWithOffset(place, instant = false) {
            if (!this.map) return;
            const lat = parseFloat(place.lattitude);
            const lng = parseFloat(place.longtitude);
            const latlng = new kakao.maps.LatLng(lat, lng);
            
            if (this.isMobile && this.bottomSheetHeight > 0) {
                const projection = this.map.getProjection();
                if (projection) {
                    const containerPoint = projection.pointFromCoords(latlng);
                    // Shift map center down to keep the active marker in the visible top half
                    containerPoint.y += Math.round(this.bottomSheetHeight / 2);
                    const offsetLatLng = projection.coordsFromPoint(containerPoint);
                    if (instant) {
                        this.map.setCenter(offsetLatLng);
                    } else {
                        this.map.panTo(offsetLatLng);
                    }
                    return;
                }
            }
            if (instant) {
                this.map.setCenter(latlng);
            } else {
                this.map.panTo(latlng);
            }
        },
        fetchCurrentUser() {
            fetch('/api/users/current/')
                .then(res => res.json())
                .then(data => {
                    this.user = data.user;
                    this.selectedUser = data.user.username;
                    this.usersList = data.users_list;
                    
                    this.fetchHearts();
                })
                .catch(err => console.error("Error fetching user:", err));
        },
        fetchHearts() {
            fetch('/api/places/hearts/')
                .then(res => res.json())
                .then(data => {
                    this.heartedPlaces = data;
                    this.updateMarkers(true);
                })
                .catch(err => console.error("Error fetching hearts:", err));
        },
        switchUser() {
            fetch('/api/users/switch/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({ username: this.selectedUser })
            })
            .then(res => res.json())
            .then(() => {
                this.fetchCurrentUser();
            })
            .catch(err => console.error("Error switching user:", err));
        },
        searchByCategory(cat) {
            this.searchCategory = cat;
            this.searchQuery = cat;
            this.searchInCurrentBounds();
        },
        searchInCurrentBounds() {
            if (!this.searchQuery.trim()) return;
            this.searching = true;
            this.showReSearchBtn = false;
            
            const ps = new kakao.maps.services.Places();
            const bounds = this.map.getBounds();
            
            ps.keywordSearch(this.searchQuery, (data, status, pagination) => {
                this.searching = false;
                if (status === kakao.maps.services.Status.OK) {
                    this.searchResults = data.map(item => ({
                        id: 'kakao_' + item.id,
                        name: item.place_name,
                        address: item.road_address_name || item.address_name,
                        phone: item.phone,
                        category: item.category_name,
                        lattitude: item.y,
                        longtitude: item.x,
                        url: item.place_url
                    }));
                    this.activeTab = 'results';
                    this.updateMarkers(true);
                } else if (status === kakao.maps.services.Status.ZERO_RESULT) {
                    alert('현 지도 영역 내에 검색 결과가 없습니다.');
                    this.searchResults = [];
                    this.updateMarkers(true);
                } else if (status === kakao.maps.services.Status.ERROR) {
                    alert('검색 중 오류가 발생했습니다.');
                }
            }, {
                bounds: bounds,
                useMapBounds: true
            });
        },
        searchPlaces() {
            if (!this.searchQuery.trim()) return;
            this.searching = true;
            this.showReSearchBtn = false;
            
            const ps = new kakao.maps.services.Places();
            
            ps.keywordSearch(this.searchQuery, (data, status, pagination) => {
                this.searching = false;
                if (status === kakao.maps.services.Status.OK) {
                    this.searchResults = data.map(item => ({
                        id: 'kakao_' + item.id,
                        name: item.place_name,
                        address: item.road_address_name || item.address_name,
                        phone: item.phone,
                        category: item.category_name,
                        lattitude: item.y,
                        longtitude: item.x,
                        url: item.place_url
                    }));
                    this.activeTab = 'results';
                    this.updateMarkers();
                    
                    if (this.searchResults.length > 0) {
                        this.focusPlace(this.searchResults[0]);
                    }
                } else if (status === kakao.maps.services.Status.ZERO_RESULT) {
                    alert('검색 결과가 존재하지 않습니다.');
                    this.searchResults = [];
                    this.updateMarkers();
                } else if (status === kakao.maps.services.Status.ERROR) {
                    alert('검색 중 오류가 발생했습니다.');
                }
            });
        },
        toggleHeart(place) {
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
            
            fetch('/api/places/heart/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify(bodyData)
            })
            .then(res => res.json())
            .then(data => {
                this.fetchHearts();
            })
            .catch(err => console.error("Error toggling heart:", err));
        },
        isHearted(place) {
            if (place.id && !String(place.id).startsWith('kakao_')) {
                return this.heartedPlaces.some(h => h.place.id === place.id);
            } else {
                return this.heartedPlaces.some(h => h.place.name === place.name && h.place.address === place.address);
            }
        },
        togglePin(place) {
            const index = this.pinnedPlaces.findIndex(p => {
                if (p.id && place.id && !String(p.id).startsWith('kakao_') && !String(place.id).startsWith('kakao_')) {
                    return p.id === place.id;
                }
                return p.name === place.name && p.address === place.address;
            });
            
            if (index > -1) {
                this.pinnedPlaces.splice(index, 1);
            } else {
                this.pinnedPlaces.push(place);
            }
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
            const themes = {
                'default': '설렘 가득 💖',
                'healing': '여유힐링 🌿',
                'activity': '액티비티 🏃',
                'culture': '예술문화 🎨'
            };
            return themes[this.theme] || '기본 테마';
        },
        initMap() {
            const container = document.getElementById('map');
            const options = {
                center: new kakao.maps.LatLng(37.5665, 126.9780), // default to Seoul
                level: 5
            };
            this.map = new kakao.maps.Map(container, options);
            
            kakao.maps.event.addListener(this.map, 'dragend', () => {
                if (this.searchQuery) this.showReSearchBtn = true;
            });
            kakao.maps.event.addListener(this.map, 'zoom_changed', () => {
                if (this.searchQuery) this.showReSearchBtn = true;
            });

            // Perform initial search with region keyword to show maps right away
            if (this.searchQuery) {
                this.searchPlaces();
            }
        },
        focusPlace(place) {
            if (!this.map) return;
            this.focusedPlace = place;
            this.panToPlaceWithOffset(place);

            const matchPlace = (p) => {
                if (p.id && place.id && !String(p.id).startsWith('kakao_') && !String(place.id).startsWith('kakao_')) {
                    return p.id === place.id;
                }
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
                        targetItem.scrollIntoView({
                            behavior: 'smooth',
                            block: 'center'
                        });
                    }
                }, 10);
            });
        },
        updateMarkers(preserveBounds = false) {
            if (!this.map) return;
            
            // Clear previous markers & overlays
            this.markers.forEach(m => m.setMap(null));
            this.markers = [];
            this.customOverlays.forEach(o => o.setMap(null));
            this.customOverlays = [];
            
            const bounds = new kakao.maps.LatLngBounds();
            let hasPoints = false;
            
            // 1. Add Search Results markers
            this.searchResults.forEach((p, idx) => {
                const lat = parseFloat(p.lattitude).toFixed(5);
                const lng = parseFloat(p.longtitude).toFixed(5);
                const latlng = new kakao.maps.LatLng(lat, lng);
                // Create custom marker image using SVG string
                const brandColor = '#FF5A5F';
                const fillColor = '#FFFFFF';
                const svgString = `
                        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="${brandColor}" stroke-width="2">
                            <path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z" fill="${fillColor}"></path>
                            <circle cx="12" cy="10" r="3" fill="${brandColor}"></circle>
                        </svg>
                    `.trim();
                // 카카오 맵이 인식할 수 있도록 base64 인코딩 진행
                const imageSrc = `data:image/svg+xml;base64,${btoa(encodeURIComponent(svgString).replace(/%([0-9A-F]{2})/g, (match, p1) => String.fromCharCode('0x' + p1)))}`;

                // 2. 마커 이미지 설정 (40x40 크기 예시)
                const imageSize = new kakao.maps.Size(36, 36);
                const imageOption = { offset: new kakao.maps.Point(18, 36) }; // 핀의 뾰족한 하단 중앙을 기준점으로 잡음

                const markerImage = new kakao.maps.MarkerImage(imageSrc, imageSize, imageOption);

                // 3. 마커 생성
                const marker = new kakao.maps.Marker({
                    map: this.map,
                    position: latlng,
                    title: p.name,
                    image: markerImage
                });
                
                this.markers.push(marker);
                bounds.extend(latlng);
                hasPoints = true;
                
                // Add click listener
                kakao.maps.event.addListener(marker, 'click', () => {
                    this.focusPlace(p);
                });
            });
            
            // 2. Add Hearted Places markers (styled marker images)
            this.heartedPlaces.forEach(h => {
                const p = h.place;
                const lat = parseFloat(p.lattitude).toFixed(5);
                const lng = parseFloat(p.longtitude).toFixed(5);
                const latlng = new kakao.maps.LatLng(lat, lng);
                
                const heartSvg = `
                    <svg xmlns="http://www.w3.org/2000/svg" width="56" height="60" viewBox="0 0 56 60">
                        <defs>
                            <filter id="heart-shadow" x="-20%" y="-20%" width="140%" height="140%">
                            <feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#ff758c" flood-opacity="0.4"/>
                            </filter>
                        </defs>
                        <!-- svgString의 부드러운 물방울 패스를 비율에 맞춰 확장 적용 -->
                        <path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z" 
                            fill="#ffffff" 
                            stroke="#ff758c" 
                            stroke-width="2" 
                            vector-effect="non-scaling-stroke"
                            filter="url(#heart-shadow)"
                            transform="translate(1.6, 3.6) scale(2.2)"/>
                        <!-- 정중앙에 배치된 하트 이모티콘 -->
                        <text x="28" y="25.5" font-size="16" font-family="-apple-system, BlinkMacSystemFont, sans-serif" text-anchor="middle" dominant-baseline="middle">💖</text>
                    </svg>
                    `.trim();

                const imageSrc = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(heartSvg);
                const imageSize = new kakao.maps.Size(40, 50);
                const imageOption = { offset: new kakao.maps.Point(20, 43) };
                
                const markerImage = new kakao.maps.MarkerImage(imageSrc, imageSize, imageOption);
                
                const marker = new kakao.maps.Marker({
                    map: this.map,
                    position: latlng,
                    title: p.name,
                    image: markerImage
                });
                
                this.markers.push(marker);
                bounds.extend(latlng);
                hasPoints = true;
                
                // Add click listener
                kakao.maps.event.addListener(marker, 'click', () => {
                    this.focusPlace(p);
                });
            });
            
            // 3. Add Pinned Places markers
            this.pinnedPlaces.forEach(pinnedPlace => {
                const lat = parseFloat(pinnedPlace.lattitude).toFixed(5);
                const lng = parseFloat(pinnedPlace.longtitude).toFixed(5);
                const latlng = new kakao.maps.LatLng(lat, lng);
                
                const pinSvg = `
                    <svg xmlns="http://www.w3.org/2000/svg" width="56" height="60" viewBox="0 0 56 60">
                        <defs>
                            <filter id="pin-shadow" x="-20%" y="-20%" width="140%" height="140%">
                            <feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#3b82f6" flood-opacity="0.4"/>
                            </filter>
                        </defs>
                        <path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z" 
                            fill="#3b82f6" 
                            stroke="#ffffff" 
                            stroke-width="2" 
                            vector-effect="non-scaling-stroke"
                            filter="url(#pin-shadow)"
                            transform="translate(1.6, 3.6) scale(2.2)"/>
                        <text x="28" y="25.5" font-size="16" font-family="-apple-system, BlinkMacSystemFont, sans-serif" fill="white" text-anchor="middle" dominant-baseline="middle">📍</text>
                    </svg>
                `.trim();

                const imageSrc = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(pinSvg);
                const imageSize = new kakao.maps.Size(40, 50);
                const imageOption = { offset: new kakao.maps.Point(20, 43) };
                
                const markerImage = new kakao.maps.MarkerImage(imageSrc, imageSize, imageOption);
                
                const marker = new kakao.maps.Marker({
                    map: this.map,
                    position: latlng,
                    title: pinnedPlace.name,
                    image: markerImage,
                    zIndex: 999
                });
                
                this.markers.push(marker);
                
                kakao.maps.event.addListener(marker, 'click', () => {
                    this.focusPlace(pinnedPlace);
                });
            });

            // Re-adjust bounds
            if (!preserveBounds && hasPoints && this.searchResults.length > 0) {
                if (this.isMobile && this.bottomSheetHeight > 0) {
                    this.map.setBounds(bounds, 40, 20, this.bottomSheetHeight + 40, 20);
                } else {
                    this.map.setBounds(bounds);
                }
            }
        },
        generateCourse() {
            if (!this.region) return;
            this.generating = true;
            
            const requestBody = {
                region: this.region,
                theme: this.theme
            };
            if (this.pinnedPlaces.length > 0) {
                requestBody.liked_places = this.pinnedPlaces;
            }
            
            fetch('/api/generate-course-personalized/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify(requestBody)
            })
            .then(res => {
                if (res.ok) return res.json();
                throw new Error("코스 생성 실패");
            })
            .then(data => {
                window.location.href = `/courses/${data.course_id}/`;
            })
            .catch(err => {
                alert("코스 생성에 실패했습니다.");
                console.error(err);
            })
            .finally(() => {
                this.generating = false;
            });
        },
        getCsrfToken() {
            const input = document.querySelector('[name=csrfmiddlewaretoken]');
            return input ? input.value : '';
        }
    }
}).mount('#app');
