export async function fetchCurrentUser() {
    const res = await fetch('/api/users/current/');
    if (!res.ok) throw new Error("Failed to fetch user");
    return res.json();
}

export async function fetchHearts() {
    const res = await fetch('/api/places/hearts/');
    if (!res.ok) throw new Error("Failed to fetch hearts");
    return res.json();
}

export async function switchUser(username, csrfToken) {
    const res = await fetch('/api/users/switch/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken
        },
        body: JSON.stringify({ username })
    });
    if (!res.ok) throw new Error("Failed to switch user");
    return res.json();
}

export async function toggleHeartAPI(place, csrfToken) {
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

export async function generateCourseAPI(requestBody, csrfToken) {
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
