import asyncio
import json
import logging
import struct
import time

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

import config
from camera import CameraStream

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("camera-stream")

app = FastAPI(title="Real-Time Camera Streaming System")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

camera = CameraStream()


def server_now_ms():
    return time.time() * 1000


@app.on_event("shutdown")
def shutdown_event():
    camera.release()


@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {}
    )

@app.websocket("/ws")
async def video_ws(websocket: WebSocket):

    await websocket.accept()

    async def send_frames():

        agg = {
            "read": 0.0,
            "encode": 0.0,
            "send": 0.0,
            "n": 0,
        }

        last_log = time.monotonic()
        last_timestamp = 0

        while True:

            data = camera.get_frame_data()

            if data is None:
                await asyncio.sleep(0.001)
                continue

            # Aynı kareyi tekrar gönderme
            if data["timestamp"] == last_timestamp:
                await asyncio.sleep(0.001)
                continue

            last_timestamp = data["timestamp"]

            header = json.dumps(
                {
                    "timestamp": data["timestamp"],
                    "resolution": data["resolution"],
                }
            ).encode("utf-8")

            message = (
                struct.pack(">I", len(header))
                + header
                + data["jpeg"]
            )

            send_start = time.perf_counter()
            await websocket.send_bytes(message)
            send_ms = (time.perf_counter() - send_start) * 1000

            if config.LOG_TIMING:

                agg["read"] += data["read_ms"]
                agg["encode"] += data["encode_ms"]
                agg["send"] += send_ms
                agg["n"] += 1

                now = time.monotonic()

                if now - last_log >= config.TIMING_LOG_INTERVAL:

                    n = agg["n"]

                    logger.info(
                        "timing (avg/%d frames): read=%.1fms encode=%.1fms send=%.1fms",
                        n,
                        agg["read"] / n,
                        agg["encode"] / n,
                        agg["send"] / n,
                    )

                    agg = {
                        "read": 0.0,
                        "encode": 0.0,
                        "send": 0.0,
                        "n": 0,
                    }

                    last_log = now

    async def handle_client_messages():

        while True:

            msg = await websocket.receive_json()

            if msg.get("type") == "ping":
                await websocket.send_json(
                    {
                        "type": "pong",
                        "t0": msg.get("t0"),
                        "t1": server_now_ms(),
                    }
                )

    send_task = asyncio.create_task(send_frames())
    recv_task = asyncio.create_task(handle_client_messages())

    try:

        _, pending = await asyncio.wait(
            {send_task, recv_task},
            return_when=asyncio.FIRST_COMPLETED,
        )

        for task in pending:
            task.cancel()

    except WebSocketDisconnect:
        pass

    finally:

        send_task.cancel()
        recv_task.cancel()


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "server_time": server_now_ms(),
    }