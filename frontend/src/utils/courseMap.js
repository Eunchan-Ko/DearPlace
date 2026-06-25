/*
 * 코스 카드의 미니맵(경로 미리보기) 좌표 계산.
 * popular_courses / landing 등 여러 곳에 중복돼 있던 로직을 단일 출처로.
 */

export function getCourseRegion(course) {
  const firstAddress =
    course && course.details && course.details[0] && course.details[0].place
      ? course.details[0].place.address
      : '';
  if (!firstAddress) return '코스 지역';
  const parts = firstAddress.split(/\s+/).filter(Boolean);
  return parts.slice(0, 2).join(' ') || parts[0] || '코스 지역';
}

export function getMiniMapPoints(course) {
  const details = (course && course.details ? course.details : []).filter(
    (d) => d.place && d.place.lattitude != null && d.place.longtitude != null,
  );
  if (!details.length) {
    return [
      { x: 22, y: 68 },
      { x: 52, y: 44 },
      { x: 78, y: 30 },
    ];
  }

  const coords = details
    .map((d) => ({
      lat: parseFloat(d.place.lattitude),
      lng: parseFloat(d.place.longtitude),
    }))
    .filter((p) => Number.isFinite(p.lat) && Number.isFinite(p.lng));

  if (!coords.length) return [{ x: 50, y: 50 }];

  const minLat = Math.min(...coords.map((p) => p.lat));
  const maxLat = Math.max(...coords.map((p) => p.lat));
  const minLng = Math.min(...coords.map((p) => p.lng));
  const maxLng = Math.max(...coords.map((p) => p.lng));
  const latRange = maxLat - minLat || 0.01;
  const lngRange = maxLng - minLng || 0.01;

  return coords.map((p) => ({
    x: 16 + ((p.lng - minLng) / lngRange) * 68,
    y: 78 - ((p.lat - minLat) / latRange) * 56,
  }));
}

export function getMiniMapPolyline(course) {
  return getMiniMapPoints(course)
    .map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`)
    .join(' ');
}
