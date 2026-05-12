from fastapi import APIRouter, Depends, File, UploadFile

from app.main_dependencies import get_screenshot_service
from app.schemas import ScreenshotCaptureRequest, ScreenshotCaptureResponse, ScreenshotUploadResponse
from app.services.screenshot_service import ScreenshotService

router = APIRouter(prefix="/screenshots", tags=["screenshots"])


@router.post("/upload", response_model=ScreenshotUploadResponse)
async def upload_screenshot(
    file: UploadFile = File(...),
    screenshot_service: ScreenshotService = Depends(get_screenshot_service),
) -> ScreenshotUploadResponse:
    screenshot_id, path = await screenshot_service.save_upload(file)
    return ScreenshotUploadResponse(screenshot_id=screenshot_id, path=path)


@router.post("/capture", response_model=ScreenshotCaptureResponse)
async def capture_screenshot(
    request: ScreenshotCaptureRequest,
    screenshot_service: ScreenshotService = Depends(get_screenshot_service),
) -> ScreenshotCaptureResponse:
    path = await screenshot_service.capture_chart(request.symbol, request.timeframe)
    return ScreenshotCaptureResponse(path=path)
