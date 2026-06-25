try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.chrome.options import Options
    from selenium.common.exceptions import (
        NoSuchElementException,
        TimeoutException,
        WebDriverException,
    )
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

import atexit
import threading
import time


# 평점 span.num_star은 페이지가 뜨면 1초 이내에 렌더된다. 평점이 없는 장소에서
# 불필요하게 오래 기다리지 않도록 대기 한도를 짧게 둔다(기존 7초 → 4초).
RATING_WAIT_SECONDS = 4
# 한 드라이버로 너무 많은 페이지를 열면 메모리가 누적되므로 일정 횟수마다 재생성한다.
DRIVER_RECYCLE_AFTER = 80

# WebDriver는 스레드 안전하지 않으므로 워커 스레드별로 드라이버를 따로 둔다.
# 종료 시 일괄 정리를 위해 생성된 드라이버를 전역에도 등록한다.
_thread_local = threading.local()
_drivers_lock = threading.Lock()
_all_drivers = []


def _build_chrome_options():
    # 브라우저 창을 띄우지 않는 Headless 모드 및 보안 옵션 설정
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    # 봇 차단을 방지하기 위한 유저 에이전트 설정
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    # 평점 텍스트만 필요하므로 이미지 로드를 끄고, 모든 리소스 로드를 기다리지 않는
    # eager 전략으로 페이지 로드를 크게 단축한다(콜드 호출 3.7s → 0.8s 수준).
    chrome_options.page_load_strategy = "eager"
    chrome_options.add_argument("--blink-settings=imagesEnabled=false")
    chrome_options.add_experimental_option(
        "prefs", {"profile.managed_default_content_settings.images": 2}
    )
    return chrome_options


def _get_driver():
    """현재 스레드 전용 헤드리스 크롬 드라이버를 반환한다(없으면 생성).
    매 호출마다 브라우저를 새로 띄우지 않고 재사용하여 크롬 콜드스타트 비용을 제거한다."""
    driver = getattr(_thread_local, "driver", None)
    uses = getattr(_thread_local, "uses", 0)
    if driver is not None and uses >= DRIVER_RECYCLE_AFTER:
        _reset_driver()
        driver = None
    if driver is None:
        driver = webdriver.Chrome(options=_build_chrome_options())
        _thread_local.driver = driver
        _thread_local.uses = 0
        with _drivers_lock:
            _all_drivers.append(driver)
    _thread_local.uses = getattr(_thread_local, "uses", 0) + 1
    return driver


def _reset_driver():
    """세션이 끊겼거나 재생성이 필요할 때 현재 스레드 드라이버를 정리한다."""
    driver = getattr(_thread_local, "driver", None)
    if driver is not None:
        try:
            driver.quit()
        except Exception:
            pass
        with _drivers_lock:
            try:
                _all_drivers.remove(driver)
            except ValueError:
                pass
    _thread_local.driver = None
    _thread_local.uses = 0


@atexit.register
def _close_all_drivers():
    """프로세스 종료 시 살아있는 드라이버를 모두 닫는다."""
    with _drivers_lock:
        for driver in _all_drivers:
            try:
                driver.quit()
            except Exception:
                pass
        _all_drivers.clear()


def _rating_from_place_page(driver, place_url):
    """
    카카오 장소 상세 페이지(https://place.map.kakao.com/{id})에 직접 접속하여
    <span class="num_star">3.9</span> 의 평점 숫자를 추출합니다.
    """
    driver.get(place_url)

    # 평점 요소가 동적으로 로드될 때까지 대기(있으면 1초 이내 등장)
    wait = WebDriverWait(driver, RATING_WAIT_SECONDS)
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
    search_box.clear()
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

    드라이버는 스레드별로 재사용되며, 세션이 끊긴 경우 1회 재생성 후 재시도합니다.
    """
    if not SELENIUM_AVAILABLE:
        return None

    if not place_url and not name:
        return None

    for _ in range(2):
        try:
            driver = _get_driver()
            if place_url:
                return _rating_from_place_page(driver, place_url)
            return _rating_from_keyword_search(driver, name)
        except (TimeoutException, NoSuchElementException, ValueError):
            # 평점 요소가 없거나 텍스트 변환 실패 시 평점 없음(None) 처리
            return None
        except WebDriverException:
            # 드라이버 세션이 끊긴 경우: 드라이버를 새로 만들어 한 번 더 시도
            _reset_driver()
            continue
        except Exception:
            # 기타 예외는 드라이버를 정리하고 안전하게 None 반환
            _reset_driver()
            return None
    return None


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
