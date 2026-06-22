try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.chrome.options import Options
    from selenium.common.exceptions import NoSuchElementException, TimeoutException
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

import time


def _build_chrome_options():
    # 브라우저 창을 띄우지 않는 Headless 모드 및 보안 옵션 설정
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    # 봇 차단을 방지하기 위한 유저 에이전트 설정
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    return chrome_options


def _rating_from_place_page(driver, place_url):
    """
    카카오 장소 상세 페이지(https://place.map.kakao.com/{id})에 직접 접속하여
    <span class="num_star">3.9</span> 의 평점 숫자를 추출합니다.
    """
    driver.get(place_url)

    # 평점 요소가 동적으로 로드될 때까지 최대 7초 대기
    wait = WebDriverWait(driver, 7)
    rating_element = wait.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "span.num_star"))
    )
    rating_text = rating_element.text.strip()
    return float(rating_text) if rating_text else None


def _rating_from_keyword_search(driver, name):
    """
    (폴백) 카카오 장소 URL이 없는 경우, 상호명으로 카카오맵을 검색해
    첫 번째 결과의 별점을 추출합니다.
    """
    driver.get("https://map.kakao.com/")

    wait = WebDriverWait(driver, 5)
    search_box = wait.until(EC.presence_of_element_located((By.ID, "search.keyword.query")))
    search_box.send_keys(name)
    search_box.send_keys(Keys.ENTER)

    # 검색 결과가 동적으로 로드되는 시간 확보
    time.sleep(1.5)

    try:
        rating_element = driver.find_element(By.CSS_SELECTOR, ".PlaceItem .rating .num")
        rating_text = rating_element.text.strip()
        return float(rating_text) if rating_text else None
    except NoSuchElementException:
        try:
            rating_element = driver.find_element(By.CSS_SELECTOR, ".score .num")
            return float(rating_element.text.strip())
        except NoSuchElementException:
            return None  # 검색 결과가 없거나 별점이 등록되지 않은 경우


def search_rating(name=None, place_url=None):
    """
    카카오 장소 상세 페이지에서 별점을 가져옵니다.
    - place_url(예: https://place.map.kakao.com/11221819)이 있으면 해당 페이지에서
      <span class="num_star"> 값을 직접 읽어 더 정확한 평점을 반환합니다.
    - place_url이 없으면 상호명(name)으로 카카오맵을 검색하는 방식으로 폴백합니다.
    평점을 찾지 못하거나 에러 발생 시 None을 반환합니다.
    (None은 "평점 정보 없음/미조회"를 의미하며, 실제 0.0점과 구분됩니다.)
    """
    if not SELENIUM_AVAILABLE:
        return None

    if not place_url and not name:
        return None

    driver = webdriver.Chrome(options=_build_chrome_options())
    try:
        if place_url:
            return _rating_from_place_page(driver, place_url)
        return _rating_from_keyword_search(driver, name)
    except (TimeoutException, NoSuchElementException, ValueError):
        # 평점 요소가 없거나 텍스트 변환 실패 시 평점 없음 처리
        return None
    except Exception:
        # 연결 타임아웃이나 기타 예외 발생 시 안전하게 None 반환
        return None
    finally:
        # 브라우저 프로세스 완전히 종료 (메모리 누수 방지)
        driver.quit()


# --- 사용 예시(test 함수) ---
if __name__ == "__main__":
    # 장소 상세 페이지 URL 기반 조회 예시
    test_urls = [
        "https://place.map.kakao.com/11221819",
    ]
    for url in test_urls:
        rating = search_rating(place_url=url)
        print(f"[{url}] 별점: {rating}")

    # 상호명 검색 폴백 예시
    test_places = ["올디스타코", "스타벅스 강남역점", "존재하지않는가상의가게이름"]
    for place in test_places:
        rating = search_rating(name=place)
        print(f"[{place}] 별점: {rating}")