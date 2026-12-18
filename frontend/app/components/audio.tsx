"use client";
import { useEffect, useRef, useState } from "react";
import type { Chapter } from "../../lib/types";

const fmt = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const SPEEDS = [1, 1.15, 1.3, 0.9];

export function AudioPlayer({ url, duration, chapters }: { url: string; duration: number; chapters: Chapter[] }) {
  const audio = useRef<HTMLAudioElement>(null);
  const [playing, setPlaying] = useState(false);
  const [started, setStarted] = useState(false);
  const [time, setTime] = useState(0);
  const [speed, setSpeed] = useState(0);
  const [showChapters, setShowChapters] = useState(false);

  useEffect(() => {
    const a = audio.current;
    if (!a) return;
    const tick = () => setTime(a.currentTime);
    const play = () => setPlaying(true);
    const pause = () => setPlaying(false);
    a.addEventListener("timeupdate", tick);
    a.addEventListener("play", play);
    a.addEventListener("pause", pause);
    return () => { a.removeEventListener("timeupdate", tick); a.removeEventListener("play", play); a.removeEventListener("pause", pause); };
  }, []);

  const current = [...chapters].reverse().find((c) => time >= c.start) || chapters[0];
  const toggle = () => { const a = audio.current; if (!a) return; setStarted(true); if (a.paused) void a.play(); else a.pause(); };
  const jump = (c: Chapter) => { const a = audio.current; if (!a) return; a.currentTime = c.start; setStarted(true); void a.play(); };
  const nextSpeed = () => { const i = (speed + 1) % SPEEDS.length; setSpeed(i); if (audio.current) audio.current.playbackRate = SPEEDS[i]; };
  const minutes = Math.max(1, Math.round(duration / 60));

  return (
    <>
      <div className="listen" id="listen">
        <button className="button filled" onClick={toggle} aria-pressed={playing}>
          {playing ? "❚❚ Pause" : `▶ Listen · ${minutes} min`}
        </button>
        <button className="button" onClick={() => setShowChapters((v) => !v)} aria-expanded={showChapters}>Chapters</button>
        <span className="muted small">The whole edition, read aloud.</span>
      </div>
      {showChapters && (
        <ol className="chapters">
          {chapters.map((c) => (
            <li key={c.start}><button className={current === c ? "on" : ""} onClick={() => jump(c)}>{fmt(c.start)} · {c.title}</button></li>
          ))}
        </ol>
      )}
      <audio ref={audio} src={url} preload="none" />
      {started && (
        <div className="player" role="region" aria-label="Audio player">
          <div className="player-inner">
            <button className="play" onClick={toggle} aria-label={playing ? "Pause" : "Play"}>{playing ? "❚❚" : "▶"}</button>
            <div className="now">
              <div>{current?.title}</div>
              <progress max={duration || 1} value={time} aria-label="Progress" />
            </div>
            <span className="small muted">{fmt(time)} / {fmt(duration)}</span>
            <button className="speed" onClick={nextSpeed} aria-label="Playback speed">{SPEEDS[speed]}×</button>
          </div>
        </div>
      )}
    </>
  );
}
