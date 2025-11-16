from trellix_client import TrellixClient
from typing import Dict, Any
import json
import requests

# ************************************************
# 💡 핵심 패턴: 페이지 객체 패턴 (API Resource)
# 특정 도메인(여기서는 Intel)의 엔드포인트를 전담합니다.
# ************************************************


class IntelAPI:
    """
    Trellix CM 인텔리전스 피드(허용 목록) 관련 API를 전담합니다.
    """

    def __init__(self, client: TrellixClient):
        self.client = client

    # ----------------------------------------------------------------
    # Step 2: 새로운 인텔리전스 피드(허용 목록) 생성 및 초기 IOC 업로드
    # ----------------------------------------------------------------
    def create_feed(
        self, file_path: str, name: str, intel_type: str, intel_class: str
    ) -> str:
        """
        새로운 인텔리전스 피드를 생성하고 IOC 파일로 초기화합니다.

        :param file_path: 업로드할 IOC 파일의 경로
        :param name: 피드의 이름 (예: MyAllowList_Domains)
        :param intel_type: 인텔리전스 타입 (예: domain, ip-address)
        :param intel_class: 인텔리전스 클래스 (예: white-list)
        :return: 생성된 피드의 UUID 문자열
        """

        endpoint = "/wsapis/v2.0.0/intel"

        options_data = {
            "name": name,
            "intel_type": intel_type,
            "intel_class": intel_class,
        }

        # 'options' 필드는 JSON 형식의 문자열로, 'filename' 필드는 파일 객체로 전송
        data = {
            "options": (
                None,
                json.dumps(options_data),
                "application/json",
            ),  # (name, value, content_type) 형식
        }

        try:
            with open(file_path, "rb") as f:
                files = {"filename": (file_path.split("/")[-1], f, "text/plain")}

                response = self.client.post_multipart(endpoint, files=files, data=data)

            response.raise_for_status()
            result = response.json()
            feed_uuid = result.get(
                "uuid"
            )  # (💡 가정) 응답 JSON에 uuid가 포함되어 있습니다.

            if not feed_uuid:
                raise Exception(
                    "인텔리전스 피드 생성에는 성공했으나 응답에서 UUID를 찾을 수 없습니다."
                )

            print(f"✅ 피드 생성 성공: {name}, UUID: {feed_uuid}")
            return feed_uuid

        except requests.exceptions.RequestException as e:
            print(f"❌ Add Feed Failed: {e}")
            raise
        except FileNotFoundError:
            print(f"❌ 파일 경로 오류: {file_path} 파일을 찾을 수 없습니다.")
            raise

    # ----------------------------------------------------------------
    # Step 3: 허용 목록에 IOC 내용 업로드 (페이로드 업데이트)
    # ----------------------------------------------------------------
    def upload_feed_data(self, uuid: str, file_path: str) -> Dict[str, Any]:
        """
        기존에 생성된 인텔리전스 피드에 새로운 IOC 내용을 업로드(업데이트)합니다.
        """
        endpoint = f"/wsapis/v2.0.0/intel/{uuid}/feed"

        try:
            with open(file_path, "rb") as f:
                files = {"filename": (file_path.split("/")[-1], f, "text/plain")}
                response = self.client.post_multipart(endpoint, files=files)

            response.raise_for_status()
            print(f"✅ UUID {uuid} 피드 내용 업로드 성공")
            return response.json()

        except requests.exceptions.RequestException as e:
            print(f"❌ 피드 내용 업로드 실패: {e}")
            raise

    # ----------------------------------------------------------------
    # Step 4: 등록된 허용 목록의 내용 확인 (다운로드)
    # ----------------------------------------------------------------
    def download_feed_data(self, uuid: str, output_path: str) -> None:
        """
        등록된 인텔리전스 피드의 내용을 다운로드하여 파일로 저장합니다.
        """
        endpoint = f"/wsapis/v2.0.0/intel/{uuid}/feed"

        try:
            response = self.client.get(endpoint)
            response.raise_for_status()

            with open(output_path, "wb") as f:
                f.write(response.content)

            print(f"✅ UUID {uuid} 피드 내용 다운로드 성공: 저장 경로 {output_path}")

        except requests.exceptions.RequestException as e:
            print(f"❌ 피드 내용 다운로드 실패: {e}")
            raise
        except IOError:
            print(f"❌ 파일 저장 오류: {output_path}에 저장할 수 없습니다.")
            raise
