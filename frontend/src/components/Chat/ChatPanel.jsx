import { useState, useEffect, useRef } from "react";
import "./ChatPanel.css";
import axios from "axios";
import HistoryPanel from "./HistoryPanel";
import { useAvatar } from "../../avatar/useAvatar";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";

const lite = import.meta.env.PROD;
function nyraVoice(voices) {
  const english = voices.filter(v => /^en(?:[-_]|$)/i.test(v.lang) && !/\bmale\b/i.test(v.name));
  for (const pattern of [/\b(Aria|Jenny|Samantha|Ava|Zira|Hazel|Heera|Neerja|Sonia|Susan|Karen|Victoria|Moira|Tessa|Serena|Veena|Allison|Joanna|Natasha|Michelle|Emma|Salli|Libby|Catherine)\b/i, /\bfemale\b/i, /^Google US English$/i]) {
    const voice = english.find(v => pattern.test(v.name));
    if (voice) return voice;
  }
  return null;
}

const defaultMessages = [
  {
    sender: "ai",
    text: "Hello! I am your AI Avatar. How can I help you today?",
  },
];

const emotionAnimations = {
  happy: "Happy",
  sad: "Sad",
  angry: "Angry",
  thinking: "Thinking",
  neutral: "Speaking",
};

function loadHistory() {
  try {
    const saved = JSON.parse(localStorage.getItem("chatHistory"));
    return Array.isArray(saved) ? saved : [];
  } catch {
    return [];
  }
}

function errorMessage(error, fallback) {
  const detail = error.response?.data?.detail;
  return typeof detail === "string" ? detail : fallback;
}

export default function ChatPanel() {
  const { setAnimation } = useAvatar();
  const [messages, setMessages] = useState(defaultMessages);
  const [input, setInput] = useState("");
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [isThinking, setIsThinking] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [history, setHistory] = useState(loadHistory);
  const [showHistory, setShowHistory] = useState(false);
  const [currentChatId, setCurrentChatId] = useState(null);
  const [uploadedFile, setUploadedFile] = useState(null);
  const bottomRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const audioRef = useRef(null);
  const mutedRef = useRef(false);
  const isBusy = isRecording || isTranscribing || isThinking || isUploading;

  // Keep document context for follow-ups, but preview only unsent files.
  const pendingFile = uploadedFile && !messages.some((message) => message.file?.id === uploadedFile.id)
    ? uploadedFile
    : null;

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  function updateHistory(updated) {
    setHistory(updated);
    try {
      localStorage.setItem("chatHistory", JSON.stringify(updated));
    } catch (error) {
      console.warn("Chat history could not be saved in this browser.", error);
    }
  }

  function saveConversation(chatMessages) {
    const id = currentChatId ?? Date.now();
    const conversation = {
      id,
      title: chatMessages.find((message) => message.sender === "user")?.text.slice(0, 30)
        || "New Chat",
      date: history.find((chat) => chat.id === id)?.date ?? new Date().toLocaleString(),
      messages: chatMessages,
      document: uploadedFile,
    };

    if (currentChatId === null) {
      setCurrentChatId(id);
      updateHistory([conversation, ...history]);
    } else {
      updateHistory(history.map((chat) => chat.id === id ? conversation : chat));
    }
  }

  const waiting = useRef(null);
  useEffect(() => {
    window.speechSynthesis?.getVoices();
    return () => waiting.current?.();
  }, []);
  const speechRef = useRef(null);
  const [voiceError, setVoiceError] = useState("");
  useEffect(() => () => {
    audioRef.current?.pause();
    if (speechRef.current) {
      speechRef.current = null;
      window.speechSynthesis?.cancel();
    }
  }, []);

  function stopSpeech() {
    waiting.current?.();
    const audio = audioRef.current;
    audioRef.current = null;
    audio?.pause();
    if (speechRef.current) {
      speechRef.current = null;
      window.speechSynthesis?.cancel();
    }
    setVoiceError("");
    setAnimation("Idle");
  }

  function playSpeech(source, emotion, text) {
    stopSpeech();
    if (mutedRef.current) return;
    const speaking = () => setAnimation(emotionAnimations[emotion?.toLowerCase()] || "Speaking");
    const fallback = () => {
      if (mutedRef.current) return;
      const synth = window.speechSynthesis;
      const fail = () => {
        speechRef.current = null;
        setAnimation("Idle");
        setVoiceError("Speech unavailable. Check browser sound and voice settings.");
      };
      if (!synth || !window.SpeechSynthesisUtterance) return fail();
      const plain = String(text || "").replace(/```[\s\S]*?```/g, " Code block. ")
        .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1").replace(/[*#`]/g, "").trim();
      const parts = plain.match(/.{1,170}(?:\s+|$)|.{1,170}/gs) || [];
      let voice = nyraVoice(synth.getVoices());
      function next() {
        if (mutedRef.current || !parts.length) {
          speechRef.current = null;
          setAnimation("Idle");
          return;
        }
        try {
          const item = new window.SpeechSynthesisUtterance(parts.shift());
          item.voice = voice;
          item.lang = voice.lang;
          speechRef.current = item;
          item.onstart = () => { if (speechRef.current === item) speaking(); };
          item.onend = () => { if (speechRef.current === item) next(); };
          item.onerror = () => { if (speechRef.current === item) fail(); };
          if (synth.paused) synth.resume();
          synth.speak(item);
        } catch { fail(); }
      }
      if (voice) return next();
      const timer = setTimeout(() => {
        cleanup();
        voice = nyraVoice(synth.getVoices());
        if (voice) next();
        else {
          setAnimation("Idle");
          setVoiceError("No supported female English voice found. Try Microsoft Zira in Windows.");
        }
      }, 2500);
      function cleanup() {
        clearTimeout(timer);
        synth.removeEventListener("voiceschanged", ready);
        waiting.current = null;
      }
      function ready() {
        voice = nyraVoice(synth.getVoices());
        if (voice) { cleanup(); next(); }
      }
      waiting.current = cleanup;
      synth.addEventListener("voiceschanged", ready);
    };
    if (!source) return fallback();
    try {
      const audio = new Audio(source);
      audioRef.current = audio;
      audio.onplay = () => { if (audioRef.current === audio) speaking(); };
      audio.onended = () => {
        if (audioRef.current === audio) {
          audioRef.current = null;
          setAnimation("Idle");
        }
      };
      audio.onerror = () => {
        if (audioRef.current !== audio) return;
        audioRef.current = null;
        fallback();
      };
      audio.play().catch(audio.onerror);
    } catch { fallback(); }
  }

  function toggleMute() {
    mutedRef.current = !mutedRef.current;
    setIsMuted(mutedRef.current);
    if (mutedRef.current) stopSpeech();
  }

  async function sendMessage(customMessage = input) {
    const text = customMessage.trim();
    if (!text || isThinking || isUploading) return;

    stopSpeech();
    const file = pendingFile;
    const pending = [
      ...messages,
      { sender: "user", text, file },
    ];
    setMessages([...pending, { sender: "ai", loading: true }]);
    setInput("");
    setIsThinking(true);
    setAnimation("Thinking");

    try {
      const { data } = await axios.post("/chat", {
        message: text,
        document_id: uploadedFile?.id ?? null,
      });
      const finalMessages = [...pending, { sender: "ai", text: data.reply, emotion: data.emotion }];
      setMessages(finalMessages);
      saveConversation(finalMessages);
      playSpeech(data.audio, data.emotion, data.reply);
    } catch (error) {
      setMessages([...pending, {
        sender: "ai",
        text: errorMessage(error, "Could not get a reply. Try again."),
      }]);
      setAnimation("Idle");
    } finally {
      setIsThinking(false);
    }
  }

  async function startListening() {
    if (isRecording) {
      mediaRecorderRef.current.stop();
      return;
    }

    if (lite) {
      const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      const warn = () => setMessages(prev => [...prev, {sender:"ai", text:"Voice input unavailable. Check microphone access or type your question."}]);
      if (!Recognition) { warn(); return; }
      stopSpeech();
      try {
        const recognition = new Recognition();
        mediaRecorderRef.current = recognition;
        recognition.lang = "en-IN";
        recognition.onresult = event => {
          setIsRecording(false);
          sendMessage(event.results[0][0].transcript);
        };
        recognition.onerror = () => { setIsRecording(false); warn(); };
        recognition.onend = () => setIsRecording(false);
        recognition.start();
        setIsRecording(true);
      } catch { setIsRecording(false); warn(); }
      return;
    }
    let stream;
    try {
      stopSpeech();
      setAnimation("Idle");
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      const recorder = new MediaRecorder(stream);
      const chunks = [];
      mediaRecorderRef.current = recorder;
      recorder.ondataavailable = (event) => {
        if (event.data.size) chunks.push(event.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        setIsRecording(false);
        setIsTranscribing(true);
        try {
          const formData = new FormData();
          formData.append("file", new Blob(chunks, { type: recorder.mimeType }), "speech");
          const { data } = await axios.post("/speech", formData);
          if (data.text) {
            await sendMessage(data.text);
          } else {
            setMessages((previous) => [...previous, { sender: "ai", text: "No speech was detected." }]);
          }
        } catch (error) {
          setMessages((previous) => [...previous, {
            sender: "ai",
            text: errorMessage(error, "Could not transcribe the recording."),
          }]);
        } finally {
          setIsTranscribing(false);
        }
      };
      recorder.start(250);
      setIsRecording(true);
    } catch {
      stream?.getTracks().forEach((track) => track.stop());
      setMessages((previous) => [...previous, {
        sender: "ai",
        text: "Unable to access the microphone.",
      }]);
    }
  }

  function startNewChat() {
    stopSpeech();
    setMessages(defaultMessages);
    setCurrentChatId(null);
    setShowHistory(false);
    setUploadedFile(null);
    setInput("");
    setAnimation("Idle");
  }

  function loadConversation(chat) {
    stopSpeech();
    setMessages(chat.messages);
    setCurrentChatId(chat.id);
    setUploadedFile(chat.document ?? null);
    setShowHistory(false);
    setAnimation("Idle");
  }

  function deleteConversation(id) {
    updateHistory(history.filter((chat) => chat.id !== id));
    if (currentChatId === id) startNewChat();
  }

  function removeDocument() {
    setUploadedFile(null);
    if (currentChatId !== null) {
      updateHistory(history.map((chat) => chat.id === currentChatId ? { ...chat, document: null } : chat));
    }
  }

  async function uploadDocument(event) {
    const fileInput = event.target;
    const file = fileInput.files[0];
    if (!file) return;

    setIsUploading(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const { data } = await axios.post("/upload", formData);
      const document = {
        id: data.document_id,
        name: data.filename,
        size: file.size,
        type: file.type,
      };
      setUploadedFile(document);
      if (currentChatId !== null) {
        updateHistory(history.map((chat) => chat.id === currentChatId ? { ...chat, document } : chat));
      }
    } catch (error) {
      setMessages((previous) => [...previous, {
        sender: "ai",
        text: errorMessage(error, "Failed to upload the document."),
      }]);
    } finally {
      setIsUploading(false);
      fileInput.value = "";
    }
  }

return (
  <section className="chat-panel">
    <div className="chat-card">

      {/* ================= Header ================= */}

      <div className="chat-header">
        <div className="chat-title">

        <div className="chat-icon">
            ✦
        </div>

        <div className="chat-title-text">
            <h2>Nyra AI</h2>
            <p>Your Intelligent Assistant</p>
        </div>

</div>

        <div className="chat-actions">

          <button
            className="new-chat-btn"
            onClick={startNewChat}
            disabled={isBusy}
          >
            + New Chat
          </button>

          <button
            className="history-btn"
            onClick={() => setShowHistory(true)}
            disabled={isBusy}
          >
            History
          </button>

          <button
            className="history-btn"
            title={isMuted ? "Unmute" : "Mute"}
            onClick={toggleMute}
          >
            {isMuted ? "🔇" : "🔊"}
          </button>

        </div>
      </div>
     
{/* ================= Messages ================= */}

<div className="chat-messages">

  {messages.map((msg, index) => (
    <div
      key={index}
      className={`message-row ${msg.sender}`}
    >

      <div className="message-wrapper">

        <div
          className={`message ${msg.sender} ${
            msg.loading ? "loading" : ""
          }`}
        >

          {msg.file && (
            <div className="message-file-card">

              <div className="message-pdf-icon">
                📄
              </div>

              <div className="message-file-info">

                <div className="message-file-name">
                  {msg.file.name}
                </div>

                <div className="message-file-size">
                  {msg.file.type === "application/pdf"
                    ? "PDF"
                    : "DOCX"
                  }
                  {" • "}
                  {(msg.file.size / 1024 / 1024).toFixed(2)} MB
                </div>

              </div>

              {uploadedFile?.id === msg.file.id && uploadedFile && (
                <button
                  type="button"
                  className="remove-file-btn"
                  disabled={isBusy}
                  onClick={removeDocument}
                  title="Stop using this document for follow-up questions"
                  aria-label="Stop using this document for follow-up questions"
                >
                  ×
                </button>
              )}
            </div>
          )}

          {msg.loading ? (

            <div className="thinking-animation">

              <div className="thinking-dots">
                <span></span>
                <span></span>
                <span></span>
              </div>

              <span className="thinking-text">
                Nyra is thinking...
              </span>

            </div>

          ) : (

            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({
                  inline,
                  className,
                  children,
                  ...props
                }) {

                  const match = /language-(\w+)/.exec(
                    className || ""
                  );

                  if (!inline && match) {

                    return (
                      <SyntaxHighlighter
                        style={oneDark}
                        language={match[1]}
                        PreTag="div"
                        {...props}
                      >
                        {String(children).replace(/\n$/, "")}
                      </SyntaxHighlighter>
                    );

                  }

                  return (
                    <code
                      className={className}
                      {...props}
                    >
                      {children}
                    </code>
                  );

                }
              }}
            >
              {msg.text || ""}
            </ReactMarkdown>

          )}


        </div>

      </div>

    </div>
  ))}

  {voiceError && <div role="status">{voiceError}</div>}
  <div ref={bottomRef}></div>

</div>
    {/* ================= Input ================= */}

    <div className="chat-input">

      {/* Selected File Preview */}

      {pendingFile && (
        <div className="uploaded-file-card">

          <div className="uploaded-file-left">

            <div className="pdf-icon">📄</div>

            <div>
              <div className="uploaded-file-name">
                {pendingFile.name}
              </div>

              <div className="uploaded-file-type">
                {pendingFile.name.toLowerCase().endsWith(".pdf") ? "PDF" : "DOCX"} • {(pendingFile.size / 1024 / 1024).toFixed(2)} MB
              </div>
            </div>

          </div>

          <button
            className="remove-file-btn"
            onClick={removeDocument}
            disabled={isBusy}
            aria-label="Remove document"
          >
            ✕
          </button>

        </div>
      )}

      <div className="chat-input-container">

        {/* Hidden Upload */}

        <input
          id="file-upload"
          type="file"
          hidden
          accept=".pdf,.docx"
          onChange={uploadDocument}
        />

        {/* Upload */}

        <button
          type="button"
          className="upload-button"
          disabled={isBusy}
          onClick={() =>
            document.getElementById("file-upload").click()
          }
          title="Upload PDF / DOCX"
        >
          {isUploading ? (
            <span className="spinner"></span>
        ) : (
            "✛"
        )}
        </button>

        {/* Message */}

        <input
          type="text"
          disabled={isBusy}
          maxLength={6000}
          placeholder={
            isThinking
              ? "Nyra is thinking..."
              : pendingFile
              ? `Ask anything about "${pendingFile.name}"`
              : "Message Nyra..."
          }
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              sendMessage();
            }
          }}
        />

        {/* Voice */}

        <button
          className={`voice-btn ${
            isRecording ? "recording" : ""
          }`}
          onClick={startListening}
          disabled={isThinking || isUploading || isTranscribing}
          title={isRecording ? "Stop recording" : "Voice"}
        >
          {isRecording ? "⏹" : "🎙️"}
        </button>

        {/* Send */}

        <button
          type="button"
          className="send-btn"
          onClick={() => sendMessage()}
          disabled={isBusy}
          title="Send"
        >
          ➤
        </button>

      </div>

      <div className="chat-footer">

        <span>
          {pendingFile
            ? `${pendingFile.type === "application/pdf" ? "📕" : "📘"} Selected: ${pendingFile.name}`
            : "📄 PDF / DOCX Supported"}
        </span>

        <span>
          Press <b>Enter</b> to send
        </span>

      </div>

    </div> {/* chat-input */}

  </div> {/* chat-card */}

  {/* ================= History ================= */}

  <HistoryPanel
    showHistory={showHistory}
    history={history}
    loadConversation={loadConversation}
    startNewChat={startNewChat}
    deleteConversation={deleteConversation}
    closeHistory={() => setShowHistory(false)}
  />

</section>
);
}


