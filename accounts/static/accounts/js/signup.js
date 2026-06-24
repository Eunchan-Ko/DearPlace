const { createApp } = Vue;

createApp({
    compilerOptions: {
        delimiters: ['[[', ']]']
    },
    data() {
        return {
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
            csrfToken: ''
        };
    },
    watch: {
        signupUsername() {
            this.usernameChecked = false;
            this.signupUsernameMessage = '';
        },
        signupNickname() {
            this.nicknameChecked = false;
            this.signupNicknameMessage = '';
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
