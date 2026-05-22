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
            focusedPlaceId: null,
            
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
            
            const onDrag = (moveEvent) => {
                const currentY = moveEvent.touches ? moveEvent.touches[0].clientY : moveEvent.clientY;
                const deltaY = startY - currentY;
                const minHeight = 120;
                const maxHeight = Math.round(window.innerHeight * 0.85);
                const newHeight = Math.max(minHeight, Math.min(maxHeight, startHeight + deltaY));
                
                this.bottomSheetHeight = newHeight;
                
                if (this.focusedPlaceId) {
                    const place = this.searchResults.find(p => p.id === this.focusedPlaceId) || 
                                  (this.heartedPlaces.find(h => h.place.id === this.focusedPlaceId) || {}).place;
                    if (place) {
                        this.panToPlaceWithOffset(place, true);
                    }
                }
            };
            
            const endDrag = () => {
                window.removeEventListener('mousemove', onDrag);
                window.removeEventListener('mouseup', endDrag);
                window.removeEventListener('touchmove', onDrag);
                window.removeEventListener('touchend', endDrag);
                
                if (this.focusedPlaceId) {
                    const place = this.searchResults.find(p => p.id === this.focusedPlaceId) || 
                                  (this.heartedPlaces.find(h => h.place.id === this.focusedPlaceId) || {}).place;
                    if (place) {
                        this.panToPlaceWithOffset(place, false);
                    }
                }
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
                    this.updateMarkers();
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
        searchPlaces() {
            if (!this.searchQuery.trim()) return;
            this.searching = true;
            
            fetch('/api/places/create/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({ searchKeyword: this.searchQuery })
            })
            .then(res => {
                if (res.status === 201 || res.status === 200) {
                    return res.json();
                }
                throw new Error("검색 실패");
            })
            .then(data => {
                this.searchResults = data.saved_data || [];
                this.activeTab = 'results';
                this.updateMarkers();
                
                // Pan map to first search result if available
                if (this.searchResults.length > 0) {
                    this.focusPlace(this.searchResults[0]);
                }
            })
            .catch(err => {
                alert("검색결과를 가져오지 못했습니다. 키워드를 수정해 보세요.");
                console.error(err);
            })
            .finally(() => {
                this.searching = false;
            });
        },
        toggleHeart(place) {
            fetch('/api/places/heart/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({ place_id: place.id })
            })
            .then(res => res.json())
            .then(data => {
                this.fetchHearts();
            })
            .catch(err => console.error("Error toggling heart:", err));
        },
        isHearted(place) {
            return this.heartedPlaces.some(h => h.place.id === place.id);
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
            
            // Perform initial search with region keyword to show maps right away
            if (this.searchQuery) {
                this.searchPlaces();
            }
        },
        focusPlace(place) {
            if (!this.map) return;
            this.focusedPlaceId = place.id;
            this.panToPlaceWithOffset(place);
        },
        updateMarkers() {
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
                
                const marker = new kakao.maps.Marker({
                    map: this.map,
                    position: latlng,
                    title: p.name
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
  <path d="M 22 43.08 A 20 20 0 1 1 34 43.08 L 28 52 Z" fill="#ffffff" stroke="#ff758c" stroke-width="2" filter="url(#heart-shadow)"/>
  <text x="28" y="25" font-size="16" font-family="-apple-system, BlinkMacSystemFont, sans-serif" text-anchor="middle" dominant-baseline="middle">💖</text>
</svg>
`.trim();

                const imageSrc = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(heartSvg);
                const imageSize = new kakao.maps.Size(56, 60);
                const imageOption = { offset: new kakao.maps.Point(28, 52) };
                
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
            
            // Re-adjust bounds
            if (hasPoints && this.searchResults.length > 0) {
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
            
            fetch('/api/generate-course-personalized/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({
                    region: this.region,
                    theme: this.theme
                })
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
