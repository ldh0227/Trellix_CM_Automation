import os

import urllib3
from trellix_client import TrellixClient
from intel_api import IntelAPI
import dotenv

urllib3.disable_warnings()

dotenv.load_dotenv()


# ************************************************
# 💡 핵심 패턴: 설정 관리 및 Data-Driven Testing 준비
# 환경 변수를 사용하여 환경 종속적인 값(URL, 인증)을 관리합니다.
# ************************************************

# 환경 변수에서 설정 값 로드 (보안 및 환경 분리 목적)
HOST = os.environ.get("TRELLIX_HOST", "xxx.xxx.xxx.xxx")
USER = os.environ.get("TRELLIX_USER", "test")
PASSWORD = os.environ.get("TRELLIX_PASS", "test")
BASE_URL = f"https://{HOST}:443"

# 테스트 파일 생성 (실제 파일 경로로 대체되어야 합니다.)
TEMP_UPLOAD_FILE = "my_allow_list.txt"
TEMP_DOWNLOAD_FILE = "downloaded_allow_list.txt"


def create_temp_file(filename, content):
    """테스트를 위해 임시 IOC 파일을 생성합니다."""
    print(f"📝 임시 파일 생성: {filename}")
    with open(filename, "w") as f:
        f.write(content)


def run_automation_flow():
    """Trellix CM 허용 목록 관리 자동화 전체 흐름을 실행합니다."""

    # 1. API 클라이언트 초기화
    # verify_ssl=False는 cURL의 -k(insecure) 옵션에 해당합니다.
    client = TrellixClient(BASE_URL, verify_ssl=False)
    intel_api = IntelAPI(client)  # 2. 리소스 객체는 클라이언트를 주입받습니다.

    feed_uuid = None

    try:
        # ----------------------------------------------------
        # Step 1: 로그인 및 토큰 획득
        # ----------------------------------------------------
        client.login(USER, PASSWORD)

        # ----------------------------------------------------
        # Step 2: 새로운 허용 목록 생성 (초기 데이터 포함)
        # ----------------------------------------------------
        ioc_content_initial = "192.168.1.1\ndomain.com\n"
        create_temp_file(TEMP_UPLOAD_FILE, ioc_content_initial)

        feed_uuid = intel_api.create_feed(
            file_path=TEMP_UPLOAD_FILE,
            name="ldh0227_test",
            intel_type="domain",  # white-list 클래스와 함께 도메인, IP 등 지정
            intel_class="white-list",
        )

        # ----------------------------------------------------
        # Step 3: 허용 목록에 IOC 내용 업로드 (업데이트)
        # ----------------------------------------------------
        ioc_content_update = "10.0.0.5\nexample.org\n"  # 추가될 내용
        create_temp_file(TEMP_UPLOAD_FILE, ioc_content_update)
        intel_api.upload_feed_data(uuid=feed_uuid, file_path=TEMP_UPLOAD_FILE)

        # ----------------------------------------------------
        # Step 4: 등록된 허용 목록의 내용 확인 (다운로드)
        # ----------------------------------------------------
        intel_api.download_feed_data(uuid=feed_uuid, output_path=TEMP_DOWNLOAD_FILE)

        # 다운로드된 파일 내용 확인 (검증 로직)
        with open(TEMP_DOWNLOAD_FILE, "r") as f:
            downloaded_content = f.read()
            print(f"\n[다운로드된 최종 내용 확인]\n{downloaded_content.strip()}")
            # (💡 검증): 업데이트된 내용이 포함되어 있어야 합니다.
            assert "10.0.0.5" in downloaded_content

    except Exception as e:
        print(f"\n🛑 Fatal Error while Automate script running: {e}")

    finally:
        # ----------------------------------------------------
        # Step 5: 세션 종료 (무조건 실행)
        # ----------------------------------------------------
        if client.is_authenticated:
            client.logout()

        # 임시 파일 정리
        for f in [TEMP_UPLOAD_FILE, TEMP_DOWNLOAD_FILE]:
            if os.path.exists(f):
                os.remove(f)
                print(f"🗑️ 임시 파일 {f} 삭제 완료")


if __name__ == "__main__":
    run_automation_flow()
