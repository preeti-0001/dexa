const ws = new WebSocket("ws://localhost:8000/ws/audio");

let mediaRecorder;

async function startRecording() {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

  mediaRecorder = new MediaRecorder(stream, {
    mimeType: "audio/webm",
  });

  mediaRecorder.ondataavailable = async (event) => {
    if (event.data.size > 0 && ws.readyState === 1) {
      const arrayBuffer = await event.data.arrayBuffer();
      ws.send(arrayBuffer);
    }
  };

  mediaRecorder.start(250); // send chunk every 250ms
}

function stopRecording() {
  mediaRecorder.stop();
}
