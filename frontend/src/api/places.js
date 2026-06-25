import { api } from './client';

// place_id(저장된 장소) 또는 place_data(카카오 임시 장소) 둘 중 하나로 토글.
function heartBody(place) {
  const body = {};
  if (place.id && !String(place.id).startsWith('kakao_')) {
    body.place_id = place.id;
  } else {
    body.place_data = {
      name: place.name,
      address: place.address,
      category: place.category,
      lattitude: place.lattitude,
      longtitude: place.longtitude,
      naver_place_url: place.url,
    };
  }
  return body;
}

export const placesApi = {
  all: () => api.get('/places/'),
  create: (payload) => api.post('/places/create/', payload),
  toggleHeart: (place) => api.post('/places/heart/', heartBody(place)),
  hideHeart: (placeId) => api.post('/places/heart/hide/', { place_id: placeId }),
  hearts: () => api.get('/places/hearts/'),
  groupHearts: () => api.get('/places/group-hearts/'),
  rating: (payload) => api.post('/places/rating/', payload),
};
