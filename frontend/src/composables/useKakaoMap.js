/*
 * 카카오 지도 SDK 로딩 + 지도/마커/경로 유틸.
 * 기존 mapControl.js + 여러 페이지에 중복되던 지도 초기화 로직을 한 곳으로 통합.
 * SDK 키는 빌드타임 환경변수(VITE_KAKAO_MAP_JS_KEY)로 주입.
 */

let sdkPromise = null;

export function loadKakaoSdk() {
  if (window.kakao && window.kakao.maps && window.kakao.maps.Map) {
    return Promise.resolve(window.kakao);
  }
  if (sdkPromise) return sdkPromise;

  const key = import.meta.env.VITE_KAKAO_MAP_JS_KEY;
  sdkPromise = new Promise((resolve, reject) => {
    if (!key) {
      reject(new Error('VITE_KAKAO_MAP_JS_KEY 가 설정되지 않았습니다.'));
      return;
    }
    const existing = document.getElementById('kakao-maps-sdk');
    const onReady = () => window.kakao.maps.load(() => resolve(window.kakao));
    if (existing) {
      if (window.kakao && window.kakao.maps) onReady();
      else existing.addEventListener('load', onReady);
      return;
    }
    const script = document.createElement('script');
    script.id = 'kakao-maps-sdk';
    script.src = `https://dapi.kakao.com/v2/maps/sdk.js?appkey=${key}&libraries=services&autoload=false`;
    script.async = true;
    script.onload = onReady;
    script.onerror = () => reject(new Error('카카오 지도 SDK 로딩 실패'));
    document.head.appendChild(script);
  });
  return sdkPromise;
}

export function initKakaoMap(containerId, centerLat = 37.5665, centerLng = 126.978, level = 5) {
  const container = typeof containerId === 'string'
    ? document.getElementById(containerId)
    : containerId;
  const options = {
    center: new kakao.maps.LatLng(centerLat, centerLng),
    level,
  };
  return new kakao.maps.Map(container, options);
}

export function panToPlaceWithOffset(map, place, isMobile, bottomSheetHeight, instant = false) {
  if (!map) return;
  const lat = parseFloat(place.lattitude);
  const lng = parseFloat(place.longtitude);
  const latlng = new kakao.maps.LatLng(lat, lng);

  if (isMobile && bottomSheetHeight > 0) {
    const projection = map.getProjection();
    if (projection) {
      const containerPoint = projection.pointFromCoords(latlng);
      containerPoint.y += Math.round(bottomSheetHeight / 2);
      const offsetLatLng = projection.coordsFromPoint(containerPoint);
      if (instant) map.setCenter(offsetLatLng);
      else map.panTo(offsetLatLng);
      return;
    }
  }
  if (instant) map.setCenter(latlng);
  else map.panTo(latlng);
}

function getMarkerImage(type) {
  let svgString = '';
  let size = new kakao.maps.Size(40, 50);
  let offset = new kakao.maps.Point(20, 43);

  if (type === 'search') {
    const brandColor = '#4A9ACD';
    const fillColor = '#FFFFFF';
    svgString = `
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="${brandColor}" stroke-width="2">
        <path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z" fill="${fillColor}"></path>
        <circle cx="12" cy="10" r="3" fill="${brandColor}"></circle>
      </svg>`.trim();
    size = new kakao.maps.Size(36, 36);
    offset = new kakao.maps.Point(18, 36);
    const imageSrc = `data:image/svg+xml;base64,${btoa(encodeURIComponent(svgString).replace(/%([0-9A-F]{2})/g, (m, p1) => String.fromCharCode('0x' + p1)))}`;
    return new kakao.maps.MarkerImage(imageSrc, size, offset);
  } else if (type === 'heart') {
    svgString = `
      <svg xmlns="http://www.w3.org/2000/svg" width="56" height="60" viewBox="0 0 56 60">
        <defs><filter id="heart-shadow" x="-20%" y="-20%" width="140%" height="140%">
          <feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#4a9acd" flood-opacity="0.35"/>
        </filter></defs>
        <path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z"
          fill="#ffffff" stroke="#4a9acd" stroke-width="2" vector-effect="non-scaling-stroke"
          filter="url(#heart-shadow)" transform="translate(1.6, 3.6) scale(2.2)"/>
        <text x="28" y="25.5" font-size="16" font-family="-apple-system, BlinkMacSystemFont, sans-serif" text-anchor="middle" dominant-baseline="middle">💖</text>
      </svg>`.trim();
  } else if (type === 'pin') {
    svgString = `
      <svg xmlns="http://www.w3.org/2000/svg" width="56" height="60" viewBox="0 0 56 60">
        <defs><filter id="pin-shadow" x="-20%" y="-20%" width="140%" height="140%">
          <feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#3b82f6" flood-opacity="0.4"/>
        </filter></defs>
        <path d="M12 2a8 8 0 0 0-8 8c0 5.25 8 12 8 12s8-6.75 8-12a8 8 0 0 0-8-8z"
          fill="#3b82f6" stroke="#ffffff" stroke-width="2" vector-effect="non-scaling-stroke"
          filter="url(#pin-shadow)" transform="translate(1.6, 3.6) scale(2.2)"/>
        <text x="28" y="25.5" font-size="16" font-family="-apple-system, BlinkMacSystemFont, sans-serif" fill="white" text-anchor="middle" dominant-baseline="middle">📍</text>
      </svg>`.trim();
  }
  const imageSrc = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svgString);
  return new kakao.maps.MarkerImage(imageSrc, size, offset);
}

export function createMarker(map, place, type, clickCallback) {
  const lat = parseFloat(place.lattitude).toFixed(5);
  const lng = parseFloat(place.longtitude).toFixed(5);
  const latlng = new kakao.maps.LatLng(lat, lng);
  const markerImage = getMarkerImage(type);

  const options = { map, position: latlng, title: place.name, image: markerImage };
  if (type === 'pin') options.zIndex = 999;

  const marker = new kakao.maps.Marker(options);
  if (clickCallback) {
    kakao.maps.event.addListener(marker, 'click', () => clickCallback(place));
  }
  return { marker, latlng };
}

export function adjustMapBounds(map, bounds, isMobile, bottomSheetHeight) {
  if (isMobile && bottomSheetHeight > 0) {
    map.setBounds(bounds, 40, 20, bottomSheetHeight + 40, 20);
  } else {
    map.setBounds(bounds);
  }
}

export function useKakaoMap() {
  return {
    loadKakaoSdk,
    initKakaoMap,
    panToPlaceWithOffset,
    createMarker,
    adjustMapBounds,
  };
}
