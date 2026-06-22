const { createApp } = Vue;

createApp({
    compilerOptions: {
        delimiters: ['[[', ']]']
    },
    data() {
        return {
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
            csrfToken: ''
        };
    },
    watch: {
        signupUsername() {
            this.usernameChecked = false;
            this.signupUsernameMessage = '';
        }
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
                const data = await res.json().catch(() => ({}));
                if (!res.ok) {
                    throw new Error(data.error || '회원가입에 실패했습니다.');
                }
                this.setCsrfToken(data.csrf_token);
                window.location.href = '/';
            } catch (err) {
                this.signupError = err.message;
            }
        },
        goLogin() {
            window.location.href = '/?login=1';
        }
    }
}).mount('#app');
