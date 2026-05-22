const { createApp } = Vue;

createApp({
    compilerOptions: {
        delimiters: ['[[', ']]']
    },
    data() {
        return {
            mode: 'ai', // 'ai', 'search', 'popular'
            user: null,
            selectedUser: '',
            usersList: [],
            activeGroup: null,
            activeGroupId: null,
            groupsList: [],
            
            region: '',
            selectedCategories: ['명소', '카페', '맛집'],
            selectedTheme: 'default',
            generatingCourse: false,
            popularCourses: [],

            showGroupModal: false,
            newGroupName: '',
            newGroupType: 'couple',
            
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
        if (urlParams.has('theme')) this.selectedTheme = urlParams.get('theme');
    },
    watch: {
        mode(newMode) {
            if (newMode === 'popular') {
                this.fetchPopularCourses();
            }
        }
    },
    methods: {
        fetchCurrentUser() {
            fetch('/api/users/current/')
                .then(res => res.json())
                .then(data => {
                    this.user = data.user;
                    this.selectedUser = data.user.username;
                    this.activeGroup = data.active_group;
                    this.activeGroupId = data.active_group ? data.active_group.id : null;
                    this.usersList = data.users_list;
                    
                    this.fetchGroups();
                })
                .catch(err => console.error("Error fetching user:", err));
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
                this.fetchPopularCourses();
            })
            .catch(err => console.error("Error switching user:", err));
        },
        switchGroup() {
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
        createGroup() {
            if (!this.newGroupName) return;
            fetch('/api/groups/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({
                    name: this.newGroupName,
                    type: this.newGroupType
                })
            })
            .then(res => res.json())
            .then(data => {
                this.showGroupModal = false;
                this.newGroupName = '';
                this.fetchCurrentUser();
            })
            .catch(err => console.error("Error creating group:", err));
        },
        generatePersonalizedCourse() {
            if (!this.region || this.selectedCategories.length === 0){
                alert("지역과 최소 하나 이상의 카테고리를 선택해주세요.");
                return;
            } 
            this.generatingCourse = true;
            
            fetch('/api/generate-course-personalized/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({
                    region: this.region,
                    categories: this.selectedCategories,
                    theme: this.selectedTheme,
                    group_id: this.activeGroupId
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
                alert("AI 데이트 코스 생성 도중 문제가 발생했습니다. 지역명을 수정하여 다시도전 하세요.");
                console.error(err);
            })
            .finally(() => {
                this.generatingCourse = false;
            });
        },
        openAiModal() {
            this.showAiModal = true;
        },
        openPopularModal() {
            this.showPopularModal = true;
            this.fetchPopularCourses();
        },
        goToSearchWorkspace() {
            window.location.href = '/search/';
        },
        viewCourse(courseId) {
            window.location.href = `/courses/${courseId}/`;
        },
        getCsrfToken() {
            const input = document.querySelector('[name=csrfmiddlewaretoken]');
            return input ? input.value : '';
        }
    }
}).mount('#app');
