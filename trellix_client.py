import requests
import base64
from typing import Optional, Dict, Any

# ************************************************
# 💡 핵심 패턴: API 클라이언트 추상화
# 모든 API 통신을 캡슐화하고 인증 정보를 관리합니다.
# ************************************************


class TrellixClient:
    """
    Trellix CM API 통신을 위한 클라이언트 클래스.
    세션 관리 및 토큰 기반 요청을 처리합니다.
    """

    def __init__(self, base_url: str, verify_ssl: bool = False):
        self.BASE_URL = base_url.rstrip("/")
        self._session = requests.Session()
        # cURL 예시에서 -k, -s, -S 옵션을 사용하므로 SSL 검증 여부를 설정할 수 있게 합니다.
        self._session.verify = verify_ssl
        self._token: Optional[str] = None

    @property
    def is_authenticated(self) -> bool:
        """현재 토큰이 유효한지 확인합니다."""
        return self._token is not None

    def _set_auth_header(self):
        """요청 헤더에 X-FeApi-Token을 설정합니다."""
        if self._token:
            self._session.headers.update({"X-FeApi-Token": self._token})

    # ----------------------------------------------------------------
    # Step 1: API 세션 인증 및 토큰 획득
    # ----------------------------------------------------------------
    def login(self, username: str, password: str) -> Dict[str, Any]:
        """Basic 인증을 통해 로그인하고 토큰을 획득합니다."""

        # 1. Basic 인증 헤더 생성
        auth_string = f"{username}:{password}".encode("ascii")
        base64_auth = base64.b64encode(auth_string).decode("ascii")

        login_headers = {"Authorization": f"Basic {base64_auth}"}

        # 2. POST 요청
        login_url = f"{self.BASE_URL}/wsapis/v2.0.0/auth/login"

        try:
            # POST 요청 시 Body에 데이터가 없으므로 form=: 형태로 전송해야 cURL과 동일한 동작 보장
            response = self._session.post(
                login_url, headers=login_headers, data="form=:"
            )
            response.raise_for_status()  # HTTP 오류 시 예외 발생

            # 3. 토큰 획득
            # (💡 가정) Trellix API는 성공 시 세션 토큰을 'X-FeApi-Token' 응답 헤더에 반환합니다.
            self._token = response.headers.get("X-FeApi-Token")

            if not self._token:
                # API 응답 구조에 따라 토큰 획득 로직은 변경될 수 있습니다.
                raise Exception(
                    "로그인 성공했으나 응답 헤더에서 인증 토큰(X-FeApi-Token)을 찾을 수 없습니다."
                )

            self._set_auth_header()  # 이후 요청에 사용할 세션 헤더 업데이트
            print("✅ 로그인 성공 및 토큰 획득 완료")
            return {"status": "success", "token": self._token}

        except requests.exceptions.RequestException as e:
            print(f"❌ 로그인 실패: {e}")
            raise

    # ----------------------------------------------------------------
    # Step 5: API 세션 종료
    # ----------------------------------------------------------------
    def logout(self) -> bool:
        """현재 세션을 종료하고 토큰을 무효화합니다."""
        if not self.is_authenticated:
            print("🚫 이미 로그아웃되었거나 인증되지 않은 상태입니다.")
            return True

        logout_url = f"{self.BASE_URL}/wsapis/v2.0.0/auth/logout"

        try:
            # 로그아웃은 토큰 헤더만으로 인증하며, POST 요청 시 body에 데이터가 없으므로 form=: 형태로 전송
            response = self._session.post(logout_url, data="form=:")
            response.raise_for_status()

            # 성공 시 토큰 및 세션 정보 초기화
            self._token = None
            if "X-FeApi-Token" in self._session.headers:
                del self._session.headers["X-FeApi-Token"]

            print("✅ 로그아웃 성공 및 세션 종료 완료")
            return True

        except requests.exceptions.RequestException as e:
            print(f"❌ 로그아웃 실패: {e}")
            return False

    # ----------------------------------------------------------------
    # 범용 요청 메서드: 토큰을 자동으로 주입하여 요청합니다.
    # ----------------------------------------------------------------
    def get(self, endpoint: str, params: Optional[Dict] = None) -> requests.Response:
        """GET 요청을 처리합니다."""
        url = f"{self.BASE_URL}{endpoint}"
        return self._session.get(url, params=params)

    def post(
        self, endpoint: str, data: Optional[Dict] = None, json: Optional[Dict] = None
    ) -> requests.Response:
        """POST 요청을 처리합니다 (일반 데이터 또는 JSON)."""
        url = f"{self.BASE_URL}{endpoint}"
        return self._session.post(url, data=data, json=json)

    def post_multipart(
        self, endpoint: str, files: Dict[str, Any], data: Optional[Dict] = None
    ) -> requests.Response:
        """multipart/form-data POST 요청을 처리합니다 (파일 업로드)."""
        url = f"{self.BASE_URL}{endpoint}"
        # requests 라이브러리는 files 인자를 사용하면 Content-Type: multipart/form-data를 자동으로 설정합니다.
        return self._session.post(url, files=files, data=data)


# ----------------------------------------------------------------
