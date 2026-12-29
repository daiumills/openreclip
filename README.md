# OpenReclip Studio
Free, local-first, open-source clip maker. Early preview v0.2.

[Interactive UI demo](https://openreclip-studio-demo.cladseal1024.chatgpt.site/) — visual preview only, without real AI processing or export.

## Español
1. Instalá Python 3.11+ y FFmpeg (incluyendo ffprobe) y agregalos al PATH.
2. Extraé esta carpeta. En Windows abrí INICIAR.bat o ejecutá `python app.py`.
3. Abrí http://127.0.0.1:8765 si no se abre automáticamente.
4. Importá un video que tengas derecho a editar, detectá momentos, seleccioná el intervalo y exportá.
5. Opcional: instalá subtítulos con `py -3 -m pip install -r requirements-captions.txt`. Whisper descarga el modelo base la primera vez y procesa los clips con CPU. Seleccioná subtítulos en el editor.

## English
Install Python 3.11+ and FFmpeg/ffprobe, ensure they are on PATH, then run `python app.py`. Open http://127.0.0.1:8765. Import a video you are authorized to edit, scan for audio highlights, adjust the clip and export. Optional captions: install requirements-captions.txt; the Whisper model downloads on first use, then runs on CPU.

## Scope
- Audio-energy ranking (heuristic, not AI semantic highlight detection).
- Local uploads, editable clip timestamps, source preview, 1080x1920 MP4 export, fit or center crop.
- Optional local Whisper transcription and burned captions.
- No cloud accounts, no watermark, no paid APIs.
- Source videos and exports remain in workspace/; delete that folder when the program is closed to clear disk space.
- Browser preview depends on codec support; FFmpeg can still process many unsupported browser formats.
- This is a development preview, not an installer or finished production app. No GPU acceleration, automated face tracking, gaming event recognition, social upload, or semantic ranking yet. Windows needs in-device testing. Keep the server bound to localhost; do not deploy this backend publicly.

## Roadmap
Segment ranking with transcript context, gaming-specific split-screen layouts, batch exports, GPU backends, tests and packaging.

## Importación por enlace / Import by link (v0.2)
Install the optional importer: `py -3 -m pip install -r requirements-import.txt`.
Paste a direct link to an authorized Twitch/Kick VOD or clip, or YouTube video/Short. The importer downloads a local working copy via yt-dlp. Only completed, accessible videos are intended; no playlists, channel recording, login, DRM bypass or private-video support. Platform restrictions and extractor changes may prevent imports. Actual service downloads and Windows installation are not yet validated.

## Contributing / Contribuir
See [CONTRIBUTING.md](CONTRIBUTING.md). Issues and improvements are welcome.

## License
MIT — see [LICENSE](LICENSE). Third-party dependencies retain their own licenses.
