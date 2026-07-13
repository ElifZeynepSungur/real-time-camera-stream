// --- DOM elemanları ---
const fpsElement = document.getElementById("fps");
const latencyElement = document.getElementById("latency");
const resolutionElement = document.getElementById("resolution");
const statusElement = document.getElementById("status");
const videoStream = document.getElementById("stream");
const rttElement = document.getElementById("rtt");

// FPS
let frameCount = 0;
let lastFpsTime = performance.now();

// Saat senkronizasyonu
let clockOffset = 0;
let smoothedLatency = null;
let smoothedRtt = null;

let ws = null;

const textDecoder = new TextDecoder();

let currentUrl = null;

function connect() {

    const wsUrl = `ws://${window.location.host}/ws`;

    console.log("Connecting to:", wsUrl);

    ws = new WebSocket(wsUrl);

    ws.binaryType = "arraybuffer";

    ws.onopen = () => {

        console.log("WebSocket OPEN");

        statusElement.innerText = "Online";

        syncClock();

        setInterval(syncClock, 2000);

    };

    ws.onmessage = (event) => {

        console.log("Message received:", typeof event.data);

        if (typeof event.data === "string") {

            const data = JSON.parse(event.data);

            console.log("JSON:", data);

            if (data.type === "pong") {
                handlePong(data);
            }

            return;
        }

        handleBinaryFrame(event.data);

    };

    ws.onclose = () => {

        console.log("WebSocket CLOSED");

        statusElement.innerText = "Offline";

        setTimeout(connect, 1000);

    };

    ws.onerror = (err) => {

        console.log("WebSocket ERROR", err);

        statusElement.innerText = "Error";

    };

}

function syncClock() {

    if (ws && ws.readyState === WebSocket.OPEN) {

        ws.send(JSON.stringify({
            type: "ping",
            t0: Date.now()
        }));

    }

}

function handlePong(data) {

    const t2 = Date.now();
    const t0 = data.t0;
    const t1 = data.t1;

    clockOffset = t1 - (t0 + t2) / 2;
    console.log("clockOffset =", clockOffset);

    const rtt = t2 - t0;

    smoothedRtt =
        smoothedRtt === null
            ? rtt
            : smoothedRtt * 0.9 + rtt * 0.1;

    rttElement.innerText =
        Math.round(smoothedRtt) + " ms";

}

 function handleBinaryFrame(buffer) {

    console.log("FRAME RECEIVED");

    const view = new DataView(buffer);

    const headerLen = view.getUint32(0, false);

    const meta = JSON.parse(
        textDecoder.decode(
            new Uint8Array(buffer, 4, headerLen)
        )
    );

    console.log("META:", meta);

    const jpegBytes = new Uint8Array(
        buffer,
        4 + headerLen
    );

    const blob = new Blob(
        [jpegBytes],
        {
            type: "image/jpeg"
        }
    );

    const url = URL.createObjectURL(blob);

    if (currentUrl) {
        URL.revokeObjectURL(currentUrl);
    }

    currentUrl = url;

    videoStream.onload = () => {

        updateStats(meta);

        URL.revokeObjectURL(url);

        currentUrl = null;

    };

    videoStream.src = url;

}

function handleBinaryFrame(buffer) {

    console.log("FRAME RECEIVED");

    const view = new DataView(buffer);

    const headerLen = view.getUint32(0, false);

    const meta = JSON.parse(
        textDecoder.decode(
            new Uint8Array(buffer, 4, headerLen)
        )
    );

    console.log("META:", meta);

    const jpegBytes = new Uint8Array(
        buffer,
        4 + headerLen
    );

    const blob = new Blob(
        [jpegBytes],
        {
            type: "image/jpeg"
        }
    );

    const url = URL.createObjectURL(blob);

    if (currentUrl) {
        URL.revokeObjectURL(currentUrl);
    }

    currentUrl = url;

    videoStream.onload = () => {

        updateStats(meta);

        URL.revokeObjectURL(url);

        currentUrl = null;

    };

    videoStream.src = url;

}

function updateStats(meta) {

    if (meta.resolution) {

        resolutionElement.innerText =
            meta.resolution;

    }

    if (typeof meta.timestamp === "number") {

        const latency = (Date.now() + clockOffset) - meta.timestamp;

        smoothedLatency =
            smoothedLatency === null
                ? latency
                : smoothedLatency * 0.9 + latency * 0.1;

        latencyElement.innerText =
            Math.round(smoothedLatency) + " ms";

    }

    frameCount++;

    const now = performance.now();

    if (now - lastFpsTime >= 1000) {

        fpsElement.innerText =
            Math.round(
                frameCount * 1000 /
                (now - lastFpsTime)
            );

        frameCount = 0;

        lastFpsTime = now;

    }

}

connect();