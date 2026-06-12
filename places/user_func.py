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


def search_rating(name):
    """
    상호명을 받아 카카오맵에서 검색 후, 첫 번째 검색 결과의 별점을 반환합니다.
    발견하지 못하거나 에러 발생 시 0.0을 반환합니다.
    """
    if not SELENIUM_AVAILABLE:
        return 0.0
    """
    상호명을 받아 카카오맵에서 검색 후, 첫 번째 검색 결과의 별점을 반환합니다.
    발견하지 못하거나 에러 발생 시 0.0을 반환합니다.
    """
    # 브라우저 창을 띄우지 않는 Headless 모드 및 보안 옵션 설정
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    # 봇 차단을 방지하기 위한 유저 에이전트 설정
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    # 드라이버 실행
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        # 1. 카카오맵 접속
        driver.get("https://map.kakao.com/")
        
        # 2. 검색창이 로드될 때까지 최대 5초 대기 후 검색어 입력
        wait = WebDriverWait(driver, 5)
        search_box = wait.until(EC.presence_of_element_located((By.ID, "search.keyword.query")))
        search_box.send_keys(name)
        search_box.send_keys(Keys.ENTER)
        
        # 3. 검색 결과가 동적으로 로드되는 시간 확보 (안정적인 크롤링을 위해 필요)
        time.sleep(1.5)
        
        # 4. 첫 번째 장소 아이템의 별점(score) 요소 탐색
        try:
            # 카카오맵 검색 리스트의 첫 번째 항목 내 별점 숫자 요소 (.PlaceItem .rating .num)
            rating_element = driver.find_element(By.CSS_SELECTOR, ".PlaceItem .rating .num")
            rating_text = rating_element.text.strip()
            
            return float(rating_text) if rating_text else 0.0
            
        except NoSuchElementException:
            # 간혹 구조가 다를 경우를 대비한 보조 선택자 처리
            try:
                rating_element = driver.find_element(By.CSS_SELECTOR, ".score .num")
                return float(rating_element.text.strip())
            except NoSuchElementException:
                return 0.0  # 검색 결과가 없거나 별점이 등록되지 않은 경우
                
    except (TimeoutException, Exception):
        # 연결 타임아웃이나 기타 예외 발생 시 안전하게 0.0 반환
        return 0.0
        
    finally:
        # 브라우저 프로세스 완전히 종료 (메모리 누수 방지)
        driver.quit()

# --- 사용 예시(test 함수) ---
if __name__ == "__main__":
    test_places = ["올디스타코", "스타벅스 강남역점", "존재하지않는가상의가게이름"]
    
    for place in test_places:
        rating = search_rating(place)
        print(f"[{place}] 별점: {rating}")