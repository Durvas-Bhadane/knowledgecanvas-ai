import { useEffect, useRef, useState } from "react";
import { Mic, Square, Upload } from "lucide-react";
import { api } from "./api";
import { Busy, ErrorBox, useAction } from "./ui";
export function VoiceInput({
  onText,
  available,
  reason,
}: {
  onText: (text: string) => void;
  available: boolean;
  reason?: string;
}) {
  const recorder = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const chunks = useRef<Blob[]>([]);
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [audio, setAudio] = useState<File>();
  const [url, setUrl] = useState("");
  const action = useAction();
  useEffect(() => {
    if (!recording) return;
    const id = setInterval(() => setSeconds((x) => x + 1), 1000);
    return () => clearInterval(id);
  }, [recording]);
  useEffect(() => {
    if (!audio) return;
    const next = URL.createObjectURL(audio);
    setUrl(next);
    return () => URL.revokeObjectURL(next);
  }, [audio]);
  useEffect(
    () => () => {
      if (recorder.current?.state === "recording") recorder.current.stop();
      stream.current?.getTracks().forEach((t) => t.stop());
    },
    [],
  );
  async function start() {
    await action.run(async () => {
      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder)
        throw new Error(
          "Recording requires a supported browser and HTTPS or localhost. Upload an audio file instead.",
        );
      stream.current = await navigator.mediaDevices.getUserMedia({
        audio: true,
      });
      recorder.current = new MediaRecorder(stream.current);
      chunks.current = [];
      recorder.current.ondataavailable = (e) => {
        if (e.data.size) chunks.current.push(e.data);
      };
      recorder.current.onstop = () => {
        const mime = recorder.current?.mimeType || "audio/webm";
        setAudio(
          new File(
            chunks.current,
            `recording.${mime.includes("mp4") ? "mp4" : "webm"}`,
            { type: mime },
          ),
        );
        stream.current?.getTracks().forEach((t) => t.stop());
        setRecording(false);
      };
      recorder.current.start();
      setSeconds(0);
      setRecording(true);
    });
  }
  async function transcribe() {
    if (!audio) return;
    await action.run(async () => {
      const form = new FormData();
      form.append("file", audio);
      const result = await api<{ text: string }>("/transcription", {
        method: "POST",
        body: form,
      });
      onText(result.text);
    }, "Transcription added to the prompt. You can edit it before generation.");
  }
  return (
    <section className="voice-box">
      <div className="row">
        <Mic size={18} />
        <strong>Speak your idea</strong>
        <span className="muted">
          {recording ? `Recording · ${seconds}s` : "Record or upload audio"}
        </span>
      </div>
      {!available && (
        <p className="notice">
          {reason ||
            "Transcription is unavailable. Configure a transcription provider on the server."}
        </p>
      )}
      <div className="row">
        <button
          type="button"
          disabled={!available || action.busy}
          onClick={() => (recording ? recorder.current?.stop() : start())}
        >
          {recording ? <Square size={16} /> : <Mic size={16} />}{" "}
          {recording ? "Stop recording" : "Start recording"}
        </button>
        <label className="button">
          <Upload size={16} /> Upload audio
          <input
            className="sr-only"
            type="file"
            accept="audio/*"
            disabled={!available || recording}
            onChange={(e) => setAudio(e.target.files?.[0])}
          />
        </label>
      </div>
      {url && <audio src={url} controls />}
      {audio && (
        <button
          type="button"
          onClick={transcribe}
          disabled={action.busy || !available}
        >
          Transcribe {audio.name}
        </button>
      )}
      {action.busy && <Busy text="Transcribing audio…" />}
      <ErrorBox error={action.error} />
      {action.message && <p role="status">{action.message}</p>}
    </section>
  );
}
