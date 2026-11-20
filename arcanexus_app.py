import asyncio
import json
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import flet as ft


DEFAULT_BACKEND = "http://127.0.0.1:1121"


def fetch_json(url: str) -> dict:
    request = Request(url, headers={"Accept": "application/json"})
    with urlopen(request, timeout=4) as response:
        return json.loads(response.read().decode("utf-8"))


def main(page: ft.Page):
    page.title = "ArcaneXus"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 18
    page.scroll = ft.ScrollMode.AUTO

    endpoint = ft.TextField(
        label="Termux backend URL",
        value=DEFAULT_BACKEND,
        prefix_icon=ft.Icons.LINK,
        expand=True,
        keyboard_type=ft.KeyboardType.URL,
    )
    connection = ft.Text(
        "AWAITING HANDSHAKE",
        size=16,
        weight=ft.FontWeight.BOLD,
        color=ft.Colors.AMBER,
    )
    checked_at = ft.Text("Not checked yet", size=11, color=ft.Colors.GREY_400)
    details = ft.Column(spacing=8)

    def metric(label: str, value: str):
        return ft.Container(
            content=ft.Column(
                [
                    ft.Text(label.upper(), size=10, color=ft.Colors.CYAN_200),
                    ft.Text(value, size=15, selectable=True),
                ],
                spacing=3,
            ),
            padding=12,
            border=ft.Border.all(1, ft.Colors.BLUE_GREY_700),
            border_radius=10,
        )

    async def ping_backend(_=None):
        base = (endpoint.value or "").strip().rstrip("/")
        if not base.startswith(("http://", "https://")):
            connection.value = "INVALID BACKEND URL"
            connection.color = ft.Colors.RED
            details.controls = [ft.Text("Enter a URL beginning with http:// or https://.")]
            return

        connection.value = "CONNECTING..."
        connection.color = ft.Colors.AMBER
        details.controls = [ft.ProgressRing()]

        try:
            payload = await asyncio.to_thread(fetch_json, f"{base}/api/status")
            state = str(payload.get("status", "RESPONDING")).upper()
            connection.value = f"BACKEND {state}"
            connection.color = ft.Colors.GREEN
            load = payload.get("load_avg")
            load_text = ", ".join(f"{float(item):.2f}" for item in load) if isinstance(load, list) else "Not reported"
            shm = payload.get("shm_active")
            shm_text = "PRESENT" if shm is True else "NOT DETECTED" if shm is False else "Not reported"

            rows = [
                ("System", str(payload.get("system", "Not reported"))),
                ("Version", str(payload.get("version", "Not reported"))),
                ("Node", str(payload.get("hostname", "Not reported"))),
                ("API port", str(payload.get("port", "Not reported"))),
                ("Load average (1/5/15m)", load_text),
                ("Shared memory", shm_text),
            ]
            if isinstance(payload.get("shm_state"), dict):
                shm_state = payload["shm_state"]
                for key in ("node_id", "gate", "f_driver", "f_ingress", "delta_lambda"):
                    if key in shm_state:
                        rows.append((key.replace("_", " "), str(shm_state[key])))
            else:
                rows.append(("Detailed telemetry", "Not exposed by this backend API"))

            details.controls = [metric(label, value) for label, value in rows]
            checked_at.value = "Last handshake: " + datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")

        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
            connection.value = "BACKEND UNREACHABLE"
            connection.color = ft.Colors.RED
            details.controls = [
                ft.Text(
                    f"Could not read {base}/api/status",
                    color=ft.Colors.RED_200,
                    selectable=True,
                ),
                ft.Text(str(error), size=12, selectable=True),
                ft.Text(
                    "Start the ArcaneXus core service in Termux, then retry. "
                    "The Android app and Termux must run on the same device "
                    "for the default 127.0.0.1 address.",
                    size=12,
                ),
            ]
            checked_at.value = "Handshake failed"

    header = ft.Column(
        [
            ft.Text("ARCANEXUS", size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.CYAN_300),
            ft.Text("ANDROID EDGE CONTROL PLANE", size=12, color=ft.Colors.BLUE_GREY_200),
        ],
        spacing=2,
    )

    page.add(
        header,
        ft.Divider(color=ft.Colors.BLUE_GREY_700),
        endpoint,
        ft.Button(
            content="PING EDGE SUBSTRATE",
            icon=ft.Icons.SENSORS,
            on_click=ping_backend,
        ),
        connection,
        checked_at,
        ft.Text("BACKEND TELEMETRY", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.CYAN_200),
        details,
    )


if __name__ == "__main__":
    ft.run(main)
