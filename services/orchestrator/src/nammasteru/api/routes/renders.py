"""Stage 2 Render & Browser Video Streaming Routes."""

from __future__ import annotations

import html
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, HTMLResponse

from nammasteru.api.deps import AppContainer, get_container, require_teacher_or_admin
from nammasteru.domain.rendering import RenderManifest
from nammasteru.security.auth import TokenPayload

router = APIRouter(prefix="/renders", tags=["renders"])


@router.post("/{script_id}", response_model=RenderManifest, status_code=status.HTTP_201_CREATED)
def render_approved_script(
    script_id: str,
    _teacher: TokenPayload = Depends(require_teacher_or_admin),
    container: AppContainer = Depends(get_container),
) -> RenderManifest:
    script = container.store.get_script(script_id)
    if script is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Script not found.")
    try:
        manifest = container.compositor.render_script(script)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    container.store.save_render_manifest(manifest)
    return manifest


@router.get("/{script_id}/manifest", response_model=RenderManifest)
def get_render_manifest(
    script_id: str,
    container: AppContainer = Depends(get_container),
) -> RenderManifest:
    manifest = container.store.get_render_manifest(script_id)
    if manifest is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Render manifest not found.")
    return manifest


@router.get("/{script_id}/video")
def stream_rendered_video(
    script_id: str,
    container: AppContainer = Depends(get_container),
) -> FileResponse:
    manifest = container.store.get_render_manifest(script_id)
    if manifest is None or not Path(manifest.video_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rendered video not found.")
    return FileResponse(
        path=manifest.video_path,
        media_type="video/mp4",
        filename=f"{script_id}.mp4",
    )


@router.get("/{script_id}/watch", response_class=HTMLResponse)
def watch_rendered_video(
    script_id: str,
    container: AppContainer = Depends(get_container),
) -> HTMLResponse:
    manifest = container.store.get_render_manifest(script_id)
    if manifest is None or not Path(manifest.video_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rendered video not found.")
    safe_id = html.escape(script_id)
    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Nammasteru Lesson Player - {safe_id}</title>
</head>
<body style="font-family: system-ui, sans-serif; background: #f4f9ff; margin: 2rem; text-align: center;">
  <h1>Nammasteru Lesson Video</h1>
  <p>Script ID: <code>{safe_id}</code> | Duration: {manifest.total_duration_sec:.1f}s</p>
  <video controls autoplay style="max-width: 960px; width: 100%; border-radius: 12px; box-shadow: 0 8px 24px rgba(0,0,0,0.12);">
    <source src="/renders/{safe_id}/video" type="video/mp4" />
    Your browser does not support HTML5 video.
  </video>
</body>
</html>"""
    return HTMLResponse(content=page)
