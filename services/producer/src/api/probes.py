from fastapi import APIRouter

router = APIRouter()


@router.get("/health", summary="Проверить доступность API")
async def health() -> dict[str, str]:
    return {"status": "ok"}
