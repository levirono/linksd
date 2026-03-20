import os
import threading
import requests
from pathlib import Path
from urllib.parse import urlparse
from nicegui import ui, events

# ─── Helpers ────────────────────────────────────────────────────────────────

def get_downloads_folder() -> Path:
    """Return the system default Downloads folder."""
    return Path.home() / "Downloads"

def extract_filename(url: str, response: requests.Response) -> str:
    cd = response.headers.get("Content-Disposition", "")
    if "filename=" in cd:
        return cd.split("filename=")[-1].strip().strip('"')
    name = os.path.basename(urlparse(url).path)
    return name if name else "file"

def extract_subfolders(url: str) -> str:
    """Extract K-XXXX/UNIQUECODE from job_application_files URLs."""
    parts = [p for p in urlparse(url).path.split("/") if p]
    try:
        idx = parts.index("job_application_files")
        return os.path.join(parts[idx + 1], parts[idx + 2])
    except (ValueError, IndexError):
        return ""

def download_links(links: list[str], base_dir: Path, log):
    """Download all links, grouping by unique code subfolder."""
    log(f"📁 Saving to: {base_dir}\n")
    total = len(links)

    for i, url in enumerate(links, 1):
        if not url:
            continue
        try:
            log(f"[{i}/{total}] ⬇️  {url}")
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()

            filename = extract_filename(url, response)
            subfolders = extract_subfolders(url)
            save_dir = base_dir / subfolders if subfolders else base_dir
            save_dir.mkdir(parents=True, exist_ok=True)

            filepath = save_dir / filename
            if filepath.exists():
                filepath = save_dir / f"{filepath.stem}_{i}{filepath.suffix}"

            with open(filepath, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            log(f"  ✅ Saved: {filepath.name}\n")

        except Exception as e:
            log(f"  ❌ Failed: {e}\n")

    log("🎉 All done!")

# ─── UI ─────────────────────────────────────────────────────────────────────

@ui.page("/")
def main():
    ui.query("body").style("background: #f4f6fb;")

    with ui.column().classes("w-full max-w-2xl mx-auto q-pa-md"):

        # Header
        ui.label("🔗 Bulk File Downloader").classes("text-2xl font-bold text-center q-mb-md")

        # Folder name input (shared)
        with ui.card().classes("w-full q-mb-md"):
            ui.label("📂 Download Folder Name").classes("text-base font-semibold")
            ui.label(f"Files will be saved inside: {get_downloads_folder()} / <your folder name>") \
                .classes("text-xs text-grey q-mb-sm")
            folder_input = ui.input(
                placeholder="e.g. KENAS Applications",
                label="Folder Name"
            ).classes("w-full")

        # Tabs
        with ui.tabs().classes("w-full") as tabs:
            tab_file   = ui.tab("📄 Upload .txt File")
            tab_single = ui.tab("🔗 Paste Single Link")

        with ui.tab_panels(tabs, value=tab_file).classes("w-full"):

            # ── Tab 1: Upload txt file ──────────────────────────────────────
            with ui.tab_panel(tab_file):
                with ui.card().classes("w-full"):
                    ui.label("Upload a .txt file — one link per line").classes("text-sm text-grey q-mb-sm")
                    uploaded_links: list[str] = []

                    def handle_upload(e: events.UploadEventArguments):
                        content = e.content.read().decode("utf-8")
                        links = [l.strip() for l in content.splitlines() if l.strip()]
                        uploaded_links.clear()
                        uploaded_links.extend(links)
                        upload_status.set_text(f"✅ {len(links)} link(s) loaded from {e.name}")

                    ui.upload(
                        label="Choose .txt file",
                        on_upload=handle_upload,
                        max_files=1,
                    ).props("accept=.txt").classes("w-full")

                    upload_status = ui.label("").classes("text-sm text-grey q-mt-sm")

                    def start_file_download():
                        folder_name = folder_input.value.strip()
                        if not folder_name:
                            ui.notify("⚠️ Please enter a folder name first.", type="warning")
                            return
                        if not uploaded_links:
                            ui.notify("⚠️ No links loaded. Please upload a .txt file.", type="warning")
                            return
                        base_dir = get_downloads_folder() / folder_name
                        file_log.set_text("")
                        def log(msg): file_log.set_text(file_log.text + msg + "\n")
                        threading.Thread(
                            target=download_links,
                            args=(uploaded_links, base_dir, log),
                            daemon=True
                        ).start()

                    ui.button("⬇️  Start Download", on_click=start_file_download) \
                        .classes("q-mt-md").props("color=primary")

                ui.label("Log:").classes("text-sm font-semibold q-mt-sm")
                file_log = ui.label("").classes("text-xs text-mono whitespace-pre-wrap bg-grey-2 q-pa-sm rounded w-full")

            # ── Tab 2: Single link ──────────────────────────────────────────
            with ui.tab_panel(tab_single):
                with ui.card().classes("w-full"):
                    ui.label("Paste a single link below").classes("text-sm text-grey q-mb-sm")
                    single_link_input = ui.input(
                        label="Link",
                        placeholder="https://example.com/file.pdf"
                    ).classes("w-full")

                    def start_single_download():
                        folder_name = folder_input.value.strip()
                        link = single_link_input.value.strip()
                        if not folder_name:
                            ui.notify("⚠️ Please enter a folder name first.", type="warning")
                            return
                        if not link:
                            ui.notify("⚠️ Please paste a link.", type="warning")
                            return
                        base_dir = get_downloads_folder() / folder_name
                        single_log.set_text("")
                        def log(msg): single_log.set_text(single_log.text + msg + "\n")
                        threading.Thread(
                            target=download_links,
                            args=([link], base_dir, log),
                            daemon=True
                        ).start()

                    ui.button("⬇️  Download", on_click=start_single_download) \
                        .classes("q-mt-md").props("color=primary")

                ui.label("Log:").classes("text-sm font-semibold q-mt-sm")
                single_log = ui.label("").classes("text-xs text-mono whitespace-pre-wrap bg-grey-2 q-pa-sm rounded w-full")

ui.run(title="Bulk Downloader", port=8080, reload=False)