"""Health and offline status endpoint."""

from fastapi import APIRouter, Depends

from nammasteru.api.deps import AppContainer, get_container

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(container: AppContainer = Depends(get_container)) -> dict:
    return {
        "status": "ok",
        "offline_only": container.settings.offline_only,
        "llm_provider": container.settings.llm_provider,
    }
