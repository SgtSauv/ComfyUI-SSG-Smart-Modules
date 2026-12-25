# ==========================================================================
# SSG SMART MODULES ECOSYSTEM (V4 ARCHITECTURE)
# Designation: SgtSauv & Gemini (Joint Architecture)
# File: modules/assistant_engines/mobile_voice_ui.py
# Status: Hands-Free Mobile Voice Relay HTML/CSS/JS payload builder.
# ==========================================================================

from __future__ import annotations

# ==========================================================================
# 3D. HANDS-FREE MOBILE VOICE RELAY (GET /ssg/assistant/voice)
# ==========================================================================

_MOBILE_VOICE_HEAD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover" />
<meta name="theme-color" content="#0B0D10" />
<title>SSG Voice Relay</title>
<style>
  :root{--bg:#0B0D10;--panel:#11161D;--border:#1E293B;--cyan:#00E5FF;--emerald:#00FF88;--amber:#F59E0B;--red:#FF3B5C;--text:#E2E8F0;--muted:#8899AC;}
  *{box-sizing:border-box;-webkit-tap-highlight-color:transparent;}
  html,body{margin:0;padding:0;height:100%;background:var(--bg);color:var(--text);font-family:ui-monospace,'Cascadia Mono','SFMono-Regular',monospace;overflow:hidden;}
  .app{display:flex;flex-direction:column;height:100dvh;max-width:560px;margin:0 auto;padding:12px 14px calc(14px + env(safe-area-inset-bottom));gap:10px;}
  .hdr{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 10px;background:var(--panel);border:1px solid var(--border);border-radius:10px;}
  .hdr-title{font-size:13px;font-weight:800;color:var(--cyan);letter-spacing:.7px;}
  .pill{font-size:10px;font-weight:700;padding:4px 8px;border-radius:999px;border:1px solid var(--border);background:#070A0E;color:var(--muted);cursor:pointer;}
  .pill.on{border-color:var(--cyan);color:var(--cyan);background:rgba(0,229,255,.12);}
  .pill.ok{border-color:var(--emerald);color:var(--emerald);background:rgba(0,255,136,.12);}
  .banner{padding:8px 10px;border-radius:8px;background:#070A0F;border:1px solid rgba(0,229,255,.4);color:var(--cyan);font-size:11px;font-weight:700;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
  .https-notice{padding:6px 9px;border-radius:8px;background:rgba(245,158,11,.10);border:1px solid rgba(245,158,11,.38);color:#FCD34D;font-size:10px;line-height:1.35;text-align:center;}
  .feed{flex:1;min-height:90px;background:#06080C;border:1px solid var(--border);border-radius:10px;padding:10px;overflow-y:auto;display:flex;flex-direction:column;gap:7px;font-size:11.5px;line-height:1.4;}
  .msg{padding:8px 10px;border-radius:8px;word-break:break-word;}
  .msg.you{background:rgba(0,229,255,.12);border:1px solid rgba(0,229,255,.35);align-self:flex-end;max-width:88%;}
  .msg.bot{background:#101722;border:1px solid #1E293B;align-self:flex-start;max-width:92%;}
  .msg.sys{background:rgba(0,255,136,.07);border:1px solid rgba(0,255,136,.25);font-size:10.5px;color:#A7F3D0;}
  .transcript{min-height:42px;padding:8px 10px;border-radius:8px;background:var(--panel);border:1px solid var(--border);font-size:12px;color:#F8FAFC;display:flex;align-items:center;}
  .macros{display:flex;flex-wrap:wrap;gap:6px;}
  .chip{background:#0F151E;border:1px solid #263447;color:#CBD5E1;border-radius:999px;padding:6px 10px;font-size:10.5px;font-weight:700;cursor:pointer;}
  .chip:active,.chip:hover{border-color:var(--cyan);color:var(--cyan);background:rgba(0,229,255,.12);}
  .ptt-wrap{display:flex;flex-direction:column;align-items:center;gap:8px;padding:4px 0;}
  .ptt{width:112px;height:112px;border-radius:50%;border:3px solid var(--cyan);background:radial-gradient(circle at 35% 30%,rgba(0,229,255,.26),#0B121B 72%);color:var(--cyan);font-family:inherit;font-size:12px;font-weight:800;letter-spacing:.8px;cursor:pointer;box-shadow:0 0 26px rgba(0,229,255,.24);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;user-select:none;touch-action:manipulation;transition:transform .12s,box-shadow .18s,border-color .18s;}
  .ptt:active{transform:scale(.95);}
  .ptt.listening{border-color:var(--red);color:var(--red);background:radial-gradient(circle at 35% 30%,rgba(255,59,92,.32),#190B10 72%);box-shadow:0 0 34px rgba(255,59,92,.48);animation:pulse 1.1s infinite;}
  .ptt.busy{border-color:var(--amber);color:var(--amber);}
  @keyframes pulse{0%,100%{transform:scale(1);}50%{transform:scale(1.05);}}
  .txt-row{display:flex;gap:6px;}
  .txt-in{flex:1;background:var(--panel);border:1px solid var(--border);border-radius:8px;padding:9px 10px;color:#F8FAFC;font-family:inherit;font-size:12px;outline:none;}
  .txt-in:focus{border-color:var(--cyan);}
  .send-btn{background:rgba(0,229,255,.14);border:1px solid var(--cyan);color:var(--cyan);border-radius:8px;padding:0 14px;font-family:inherit;font-size:12px;font-weight:800;cursor:pointer;}
</style>
</head>
<body>
<div class="app">
  <div class="hdr">
    <div class="hdr-title">SSG VOICE RELAY</div>
    <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;justify-content:flex-end;">
      <button id="openMicToggle" class="pill" type="button" title="Leave Open Mic OFF if you are using open speakers without echo cancellation or a headset, or on a browser with flaky continuous listening — prevents speaker feedback loops while keeping Push-to-Talk and typing fully active. Turn Open Mic ON when using a headset, a supported browser, or a separate TTS setup for hands-free follow-up listening and TTS barge-in.">OPEN MIC OFF</button>
      <button id="ttsToggle" class="pill on" type="button">TTS ON</button>
      <span id="wsBadge" class="pill">SYNC...</span>
    </div>
  </div>
  <div id="desktopBanner" class="banner">CONNECTING TO DESKTOP SMART ASSISTANT...</div>
  <div class="https-notice"><strong>Mic Notice:</strong> Mobile microphone access requires connecting over <strong>HTTPS</strong> (<strong>Tailscale</strong> recommended)&mdash;and launching ComfyUI with <code>--listen</code> if not using a local proxy&mdash;otherwise phone browsers will block the microphone.</div>
  <div id="feed" class="feed"></div>
  <div id="transcript" class="transcript">Tap Push-to-Talk or a macro pill below...</div>
  <div id="macros" class="macros"></div>
  <div class="ptt-wrap">
    <button id="pttBtn" class="ptt" type="button"><span style="font-size:28px;line-height:1;">MIC</span><span id="pttLbl">PUSH TO TALK</span></button>
  </div>
  <div class="txt-row">
    <input id="cmdInput" class="txt-in" type="text" placeholder="Or type / refine command..." autocomplete="off" />
    <button id="sendBtn" class="send-btn" type="button">SEND</button>
  </div>
</div>"""

_MOBILE_VOICE_SCRIPT_A = """<script>
(function(){
  const MACROS = [
    {label:"Ref Sheet", tpl:"Shoot a ref set for ", auto:false},
    {label:"Translate Prompt", tpl:"Translate prompt to loaded model", auto:true},
    {label:"Mugshot Edit", tpl:"Using Mugshot, keep the face and change ", auto:false},
    {label:"Lock Vault", tpl:"Lock the Smart Vault on Hold My Beer and re-run ", auto:false},
    {label:"A/B Lane Battle", tpl:"Start an A/B lane battle", auto:true},
    {label:"Cast Setup", tpl:"Set up a regional cast for ", auto:false},
    {label:"Draft Mode", tpl:"Switch pipeline to Fast Draft Mode", auto:true},
    {label:"Full Finish", tpl:"Switch pipeline to Full Finish Mode", auto:true}
  ];
  const FOLLOWUP_LISTEN_TIMEOUT_MS = 18000;
  const OPEN_MIC_STORAGE_KEY = "ssg_assistant_open_mic";
  const OPEN_MIC_TOOLTIP = "Leave Open Mic OFF if you are using open speakers without echo cancellation or a headset, or on a browser with flaky continuous listening — prevents speaker feedback loops while keeping Push-to-Talk and typing fully active. Turn Open Mic ON when using a headset, a supported browser, or a separate TTS setup for hands-free follow-up listening and TTS barge-in.";
  const feedEl = document.getElementById("feed");
  const bannerEl = document.getElementById("desktopBanner");
  const transcriptEl = document.getElementById("transcript");
  const macrosEl = document.getElementById("macros");
  const pttBtn = document.getElementById("pttBtn");
  const pttLbl = document.getElementById("pttLbl");
  const cmdInput = document.getElementById("cmdInput");
  const sendBtn = document.getElementById("sendBtn");
  const openMicToggle = document.getElementById("openMicToggle");
  const ttsToggle = document.getElementById("ttsToggle");
  const wsBadge = document.getElementById("wsBadge");

  function readOpenMicPref(){
    try{ return window.localStorage.getItem(OPEN_MIC_STORAGE_KEY) === "1"; }catch(_){ return false; }
  }
  function writeOpenMicPref(val){
    try{ window.localStorage.setItem(OPEN_MIC_STORAGE_KEY, val ? "1" : "0"); }catch(_){}
  }

  let openMicEnabled = readOpenMicPref();
  let ttsEnabled = true;
  let voiceProvider = "browser";
  let isListening = false;
  let isSpeaking = false;
  let awaitingFollowup = false;
  let recognition = null;
  let mediaRecorder = null;
  let audioChunks = [];
  let pendingAudioEl = null;
  let pendingAudioUrl = null;
  let activeTtsResolve = null;
  let bargeInStream = null;
  let bargeInCtx = null;
  let bargeInRaf = null;
  let bargedIn = false;
  let followupDeadline = 0;
  let voiceHistory = [];
  let voiceSending = false;
  let voiceTurnSeq = 0;

  function scrollFeed(){
    const flush = () => {
      feedEl.scrollTop = feedEl.scrollHeight;
      if(feedEl.lastElementChild && feedEl.lastElementChild.scrollIntoView){
        try{ feedEl.lastElementChild.scrollIntoView({block:"end", inline:"nearest"}); }catch(_){}
      }
      feedEl.scrollTop = feedEl.scrollHeight;
    };
    flush();
    if(typeof requestAnimationFrame === "function") requestAnimationFrame(flush);
  }

  function addFeed(cls, text){
    const d = document.createElement("div");
    d.className = "msg " + cls;
    d.textContent = text;
    feedEl.appendChild(d);
    while(feedEl.children.length > 60) feedEl.removeChild(feedEl.firstChild);
    scrollFeed();
    return d;
  }

  function setPttState(mode, label){
    pttBtn.className = "ptt" + (mode ? " " + mode : "");
    pttLbl.textContent = label;
  }

  function stopBargeInMonitor(){
    if(bargeInRaf){ cancelAnimationFrame(bargeInRaf); bargeInRaf = null; }
    if(bargeInStream){ try{ bargeInStream.getTracks().forEach(t => t.stop()); }catch(_){} bargeInStream = null; }
    if(bargeInCtx){ try{ bargeInCtx.close(); }catch(_){} bargeInCtx = null; }
  }

  function stopAllTts(){
    stopBargeInMonitor();
    isSpeaking = false;
    if(pendingAudioEl){
      try{ pendingAudioEl.onended = null; pendingAudioEl.onerror = null; pendingAudioEl.pause(); }catch(_){}
      pendingAudioEl = null;
    }
    if(pendingAudioUrl){
      try{ URL.revokeObjectURL(pendingAudioUrl); }catch(_){}
      pendingAudioUrl = null;
    }
    try{ if("speechSynthesis" in window) window.speechSynthesis.cancel(); }catch(_){}
    if(activeTtsResolve){
      const fn = activeTtsResolve;
      activeTtsResolve = null;
      fn();
    }
  }

  async function startBargeInMonitor(onBargeIn){
    stopBargeInMonitor();
    if(!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if(!AC) return;
    try{
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
      });
      if(!isSpeaking){ stream.getTracks().forEach(t => t.stop()); return; }
      bargeInStream = stream;
      bargeInCtx = new AC();
      const src = bargeInCtx.createMediaStreamSource(stream);
      const analyser = bargeInCtx.createAnalyser();
      analyser.fftSize = 512;
      src.connect(analyser);
      const buf = new Float32Array(analyser.fftSize);
      let hotFrames = 0;
      const startedAt = Date.now();
      const tick = () => {
        if(!isSpeaking || !bargeInCtx){ stopBargeInMonitor(); return; }
        analyser.getFloatTimeDomainData(buf);
        let sum = 0;
        for(let i = 0; i < buf.length; i++) sum += buf[i] * buf[i];
        const rms = Math.sqrt(sum / buf.length);
        if(Date.now() - startedAt > 350 && rms > 0.065){
          hotFrames += 1;
          if(hotFrames >= 4){
            bargedIn = true;
            stopAllTts();
            onBargeIn();
            return;
          }
        } else {
          hotFrames = Math.max(0, hotFrames - 1);
        }
        bargeInRaf = requestAnimationFrame(tick);
      };
      bargeInRaf = requestAnimationFrame(tick);
    }catch(_){}
  }

  async function speakText(text, seq, onBargeIn){
    if(!ttsEnabled || !text) return;
    if(seq !== undefined && seq !== voiceTurnSeq) return;
    stopAllTts();
    bargedIn = false;
    isSpeaking = true;
    if(openMicEnabled && typeof onBargeIn === "function") startBargeInMonitor(onBargeIn);
    if(voiceProvider !== "browser"){
      try{
        const r = await fetch("/ssg/assistant/tts?t=" + Date.now(), {
          method:"POST", cache:"no-store", headers:{"Content-Type":"application/json"},
          body: JSON.stringify({text})
        });
        if(seq !== undefined && seq !== voiceTurnSeq){ stopAllTts(); return; }
        const ct = (r.headers.get("Content-Type") || "").toLowerCase();
        if(r.ok && !ct.includes("application/json")){
          const blob = await r.blob();
          if(seq !== undefined && seq !== voiceTurnSeq){ stopAllTts(); return; }
          const url = URL.createObjectURL(blob);
          pendingAudioUrl = url;
          pendingAudioEl = new Audio(url);
          await new Promise((resolve) => {
            activeTtsResolve = resolve;
            const finish = () => {
              stopBargeInMonitor();
              isSpeaking = false;
              if(pendingAudioUrl === url){ try{ URL.revokeObjectURL(url); }catch(_){} pendingAudioUrl = null; }
              pendingAudioEl = null;
              if(activeTtsResolve === resolve){ activeTtsResolve = null; resolve(); }
            };
            pendingAudioEl.onended = finish;
            pendingAudioEl.onerror = finish;
            pendingAudioEl.play().catch(finish);
          });
          return;
        }
      }catch(_){}
    }
    if(seq !== undefined && seq !== voiceTurnSeq){ stopAllTts(); return; }
    if("speechSynthesis" in window){
      await new Promise((resolve) => {
        activeTtsResolve = resolve;
        const finish = () => {
          stopBargeInMonitor();
          isSpeaking = false;
          if(activeTtsResolve === resolve){ activeTtsResolve = null; resolve(); }
        };
        try{
          window.speechSynthesis.cancel();
          const u = new SpeechSynthesisUtterance(text);
          u.rate = 1.05;
          u.onend = finish;
          u.onerror = finish;
          window.speechSynthesis.speak(u);
        }catch(_){ finish(); }
      });
    } else {
      stopAllTts();
    }
  }

  async function dispatchCommand(text){
    const cmd = String(text || "").trim();
    if(!cmd || voiceSending) return;
    voiceSending = true;
    awaitingFollowup = false;
    followupDeadline = 0;
    voiceTurnSeq += 1;
    const mySeq = voiceTurnSeq;
    stopAllTts();
    cmdInput.value = "";
    transcriptEl.textContent = cmd;
    addFeed("you", cmd);
    const pendingEl = addFeed("sys", "Thinking...");
    const priorHistory = voiceHistory.slice(-12);
    setPttState("busy", "SENDING...");
    let shouldReopenMic = false;
    try{
      const r = await fetch("/ssg/assistant/command", {
        method:"POST", cache:"no-store", headers:{"Content-Type":"application/json"},
        body: JSON.stringify({command: cmd, source: "mobile_voice", broadcast: true})
      });
      const data = await r.json();
      if(mySeq !== voiceTurnSeq){ pendingEl.remove(); return; }
      if(data.matched){
        pendingEl.remove();
        const displayReply = data.reply || data.spoken_reply || "Command dispatched to desktop.";
        const spokenReply = data.spoken_reply || displayReply;
        awaitingFollowup = Boolean(data.awaiting_followup || data.expect_voice_reply);
        shouldReopenMic = Boolean(openMicEnabled && awaitingFollowup);
        if(data.banner) bannerEl.textContent = data.banner;
        voiceHistory.push({role:"user", content:cmd}, {role:"assistant", content:displayReply});
        if(voiceHistory.length > 20) voiceHistory = voiceHistory.slice(-20);
        addFeed("bot", displayReply);
        await speakText(spokenReply, mySeq, openMicEnabled ? () => {
          if(openMicEnabled && mySeq === voiceTurnSeq){ voiceSending = false; startListening(awaitingFollowup); }
        } : null);
      }else{
        const cr = await fetch("/ssg/assistant/chat", {
          method:"POST", cache:"no-store", headers:{"Content-Type":"application/json"},
          body: JSON.stringify({message: cmd, history: priorHistory, include_bus: true, source: "mobile_voice"})
        });
        const cdata = await cr.json();
        pendingEl.remove();
        if(mySeq !== voiceTurnSeq) return;
        const reply = cdata.ok ? (cdata.reply || "Done.") : ("Error: " + (cdata.error || "Assistant unavailable"));
        const spokenReply = cdata.ok ? (cdata.spoken_reply || reply) : reply;
        if(cdata.ok){
          voiceHistory.push({role:"user", content:cmd}, {role:"assistant", content:reply});
          if(voiceHistory.length > 20) voiceHistory = voiceHistory.slice(-20);
        }
        addFeed("bot", reply);
        await speakText(spokenReply.slice(0, 240), mySeq, openMicEnabled ? () => {
          if(openMicEnabled && mySeq === voiceTurnSeq){ voiceSending = false; startListening(false); }
        } : null);
      }
    }catch(err){
      pendingEl.remove();
      addFeed("bot", "Relay error: " + err.message);
    }finally{
      voiceSending = false;
      if(!isListening) setPttState("", awaitingFollowup ? "REPLY READY" : "PUSH TO TALK");
      if(openMicEnabled && shouldReopenMic && mySeq === voiceTurnSeq && !bargedIn && !isListening){
        startListening(true);
      }
    }
  }"""

_MOBILE_VOICE_SCRIPT_B = """
  MACROS.forEach(m => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "chip"; b.textContent = m.label;
    b.onclick = () => {
      if(m.auto){ dispatchCommand(m.tpl); return; }
      cmdInput.value = m.tpl;
      cmdInput.focus();
      cmdInput.setSelectionRange(cmdInput.value.length, cmdInput.value.length);
      transcriptEl.textContent = m.tpl;
    };
    macrosEl.appendChild(b);
  });

  function syncOpenMicUi(){
    if(!openMicToggle) return;
    openMicToggle.className = "pill" + (openMicEnabled ? " on" : "");
    openMicToggle.textContent = openMicEnabled ? "OPEN MIC ON" : "OPEN MIC OFF";
    openMicToggle.title = OPEN_MIC_TOOLTIP;
  }
  syncOpenMicUi();
  if(openMicToggle){
    openMicToggle.onclick = () => {
      openMicEnabled = !openMicEnabled;
      writeOpenMicPref(openMicEnabled);
      syncOpenMicUi();
      if(!openMicEnabled){
        stopBargeInMonitor();
        followupDeadline = 0;
      }
    };
  }

  ttsToggle.onclick = () => {
    ttsEnabled = !ttsEnabled;
    ttsToggle.className = "pill" + (ttsEnabled ? " on" : "");
    ttsToggle.textContent = ttsEnabled ? "TTS ON" : "TTS OFF";
  };

  function startBrowserRecognition(isFollowup){
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if(!SR){ transcriptEl.textContent = "SpeechRecognition unsupported in this browser — use text input or Custom STT."; return; }
    stopAllTts();
    if(isFollowup && !followupDeadline) followupDeadline = Date.now() + FOLLOWUP_LISTEN_TIMEOUT_MS;
    recognition = new SR();
    recognition.lang = "en-US";
    recognition.interimResults = true;
    recognition.continuous = false;
    let finalText = "";
    let lastErr = "";
    recognition.onstart = () => {
      isListening = true;
      setPttState("listening", isFollowup ? "LISTENING (REPLY)..." : "LISTENING...");
      transcriptEl.textContent = isFollowup ? "Listening for your reply..." : "Listening...";
    };
    recognition.onspeechstart = () => { if(isSpeaking) stopAllTts(); };
    recognition.onresult = (ev) => {
      if(isSpeaking) stopAllTts();
      let interim = "";
      for(let i = ev.resultIndex; i < ev.results.length; i++){
        const tr = ev.results[i][0].transcript;
        if(ev.results[i].isFinal) finalText += tr; else interim += tr;
      }
      const combined = (finalText + " " + interim).trim();
      transcriptEl.textContent = combined || "Listening...";
      cmdInput.value = combined;
    };
    recognition.onerror = (ev) => {
      lastErr = ev.error || "";
      isListening = false;
      if(lastErr !== "no-speech" && lastErr !== "aborted"){
        followupDeadline = 0;
        setPttState("", "PUSH TO TALK");
        transcriptEl.textContent = "Mic error: " + lastErr;
      }
    };
    recognition.onend = () => {
      isListening = false;
      const text = (finalText || cmdInput.value || "").trim();
      if(text){
        followupDeadline = 0;
        setPttState("", "PUSH TO TALK");
        dispatchCommand(text);
        return;
      }
      if(openMicEnabled && isFollowup && awaitingFollowup && !voiceSending && Date.now() < followupDeadline && (lastErr === "" || lastErr === "no-speech")){
        try{ startBrowserRecognition(true); return; }catch(_){}
      }
      followupDeadline = 0;
      setPttState("", awaitingFollowup ? "TAP TO REPLY" : "PUSH TO TALK");
    };
    try{ recognition.start(); }catch(_){ isListening = false; setPttState("", "PUSH TO TALK"); }
  }

  async function toggleRemoteSttRecording(isFollowup){
    if(isListening && mediaRecorder){ mediaRecorder.stop(); return; }
    stopAllTts();
    try{
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
      });
      audioChunks = [];
      mediaRecorder = new MediaRecorder(stream);
      let vadCtx = null, vadRaf = null;
      const stopVad = () => {
        if(vadRaf){ cancelAnimationFrame(vadRaf); vadRaf = null; }
        if(vadCtx){ try{ vadCtx.close(); }catch(_){} vadCtx = null; }
      };
      mediaRecorder.ondataavailable = e => { if(e.data && e.data.size > 0) audioChunks.push(e.data); };
      mediaRecorder.onstop = async () => {
        stopVad();
        stream.getTracks().forEach(t => t.stop());
        isListening = false;
        setPttState("busy", "TRANSCRIBING...");
        const blob = new Blob(audioChunks, {type: mediaRecorder.mimeType || "audio/webm"});
        const fd = new FormData();
        fd.append("file", blob, "voice.webm");
        try{
          const r = await fetch("/ssg/assistant/stt", {method:"POST", body:fd});
          const d = await r.json();
          if(d.ok && d.text){ dispatchCommand(d.text); }
          else { transcriptEl.textContent = "STT error: " + (d.error || "no speech"); setPttState("", "PUSH TO TALK"); }
        }catch(err){ transcriptEl.textContent = "STT upload failed: " + err.message; setPttState("", "PUSH TO TALK"); }
      };
      mediaRecorder.start();
      isListening = true;
      setPttState("listening", isFollowup ? "LISTENING (REPLY)..." : "TAP TO SEND");
      transcriptEl.textContent = isFollowup ? "Listening for your reply..." : "Recording audio for remote STT...";
      if(isFollowup){
        const AC = window.AudioContext || window.webkitAudioContext;
        if(AC){
          try{
            vadCtx = new AC();
            const src = vadCtx.createMediaStreamSource(stream);
            const an = vadCtx.createAnalyser();
            an.fftSize = 512;
            src.connect(an);
            const buf = new Float32Array(an.fftSize);
            let heardSpeech = false;
            let lastVoiceAt = Date.now();
            const deadline = Date.now() + FOLLOWUP_LISTEN_TIMEOUT_MS;
            const checkVad = () => {
              if(!isListening || !mediaRecorder || mediaRecorder.state !== "recording"){ stopVad(); return; }
              an.getFloatTimeDomainData(buf);
              let s = 0; for(let i = 0; i < buf.length; i++) s += buf[i] * buf[i];
              const rms = Math.sqrt(s / buf.length);
              const now = Date.now();
              if(rms > 0.035){ heardSpeech = true; lastVoiceAt = now; }
              if((heardSpeech && now - lastVoiceAt > 1400) || now >= deadline){
                stopVad();
                try{ mediaRecorder.stop(); }catch(_){}
                return;
              }
              vadRaf = requestAnimationFrame(checkVad);
            };
            vadRaf = requestAnimationFrame(checkVad);
          }catch(_){}
        }
      }
    }catch(_){ startBrowserRecognition(Boolean(isFollowup)); }
  }

  function startListening(isFollowup){
    if(isListening || voiceSending) return;
    if(voiceProvider !== "browser" && navigator.mediaDevices && window.MediaRecorder){
      toggleRemoteSttRecording(Boolean(isFollowup));
      return;
    }
    startBrowserRecognition(Boolean(isFollowup));
  }

  pttBtn.onclick = () => {
    try{ if("speechSynthesis" in window) window.speechSynthesis.resume(); }catch(_){}
    if(isSpeaking){ bargedIn = true; stopAllTts(); startListening(awaitingFollowup); return; }
    if(voiceProvider !== "browser" && navigator.mediaDevices && window.MediaRecorder){
      toggleRemoteSttRecording(false);
      return;
    }
    if(isListening && recognition){ followupDeadline = 0; try{ recognition.stop(); }catch(_){} return; }
    startBrowserRecognition(false);
  };

  sendBtn.onclick = () => dispatchCommand(cmdInput.value);
  cmdInput.onkeydown = (e) => { if(e.key === "Enter"){ e.preventDefault(); dispatchCommand(cmdInput.value); } };

  async function syncState(){
    try{
      const r = await fetch("/ssg/assistant/state");
      if(!r.ok) return;
      const d = await r.json();
      if(d.banner) bannerEl.textContent = d.banner;
      if(d.config && d.config.voice_provider) voiceProvider = d.config.voice_provider;
      wsBadge.textContent = (d.active ? "DESKTOP LIVE" : "STANDBY") + " · " + voiceProvider.toUpperCase();
      wsBadge.className = "pill " + (d.active ? "ok" : "on");
    }catch(_){}
  }

  function connectWs(){
    try{
      const proto = location.protocol === "https:" ? "wss:" : "ws:";
      const ws = new WebSocket(proto + "//" + location.host + "/ws?clientId=ssg_voice_" + Math.random().toString(36).slice(2,8));
      ws.onopen = () => { wsBadge.className = "pill ok"; syncState(); };
      ws.onmessage = (ev) => {
        try{
          const msg = JSON.parse(ev.data);
          if(msg.type === "ssg_assistant_event" && msg.data){
            if(msg.data.banner) bannerEl.textContent = msg.data.banner;
            if(msg.data.entry) addFeed("sys", "[" + msg.data.entry.tag + "] " + msg.data.entry.message);
          }else if(msg.type === "ssg_assistant_state" && msg.data){
            if(msg.data.banner) bannerEl.textContent = msg.data.banner;
            if(msg.data.config && msg.data.config.voice_provider) voiceProvider = msg.data.config.voice_provider;
          }
        }catch(_){}
      };
      ws.onclose = () => { wsBadge.textContent = "POLL"; wsBadge.className = "pill"; };
    }catch(_){}
  }

  syncState();
  connectWs();
})();
</script>
</body>
</html>"""


def build_mobile_voice_relay_html() -> str:
    return _MOBILE_VOICE_HEAD_HTML + "\n" + _MOBILE_VOICE_SCRIPT_A + "\n" + _MOBILE_VOICE_SCRIPT_B
