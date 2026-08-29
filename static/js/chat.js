(function () {
  const chatWindow = document.getElementById("chat-window");
  const chatForm = document.getElementById("chat-form");
  const chatInput = document.getElementById("chat-input");
  const micBtn = document.getElementById("mic-btn");
  const micStatus = document.getElementById("mic-status");
  const slotsPanel = document.getElementById("slots-panel");

  function addBubble(text, role, inputType, triageLevel) {
    const bubble = document.createElement("div");
    bubble.className = "chat-bubble " + (role === "patient" ? "from-patient" : "from-agent");

    if (inputType) {
      const tag = document.createElement("span");
      tag.className = "bubble-tag";
      tag.textContent = inputType;
      bubble.appendChild(tag);
    }

    const p = document.createElement("p");
    p.textContent = text;
    bubble.appendChild(p);

    if (triageLevel) {
      const badge = document.createElement("span");
      badge.className = "triage-badge triage-" + triageLevel;
      badge.textContent = triageLevel.replace("_", " ");
      bubble.appendChild(badge);
    }

    chatWindow.appendChild(bubble);
    chatWindow.scrollTop = chatWindow.scrollHeight;
  }

  function renderSlots(candidateSlots, triageLevel, reason) {
    if (!candidateSlots || candidateSlots.length === 0) {
      slotsPanel.style.display = "none";
      return;
    }
    slotsPanel.style.display = "block";
    slotsPanel.innerHTML = "";

    const heading = document.createElement("h4");
    heading.textContent = "Suggested nearest appointment slots";
    slotsPanel.appendChild(heading);

    const list = document.createElement("div");
    list.style.display = "flex";
    list.style.flexWrap = "wrap";
    list.style.gap = "8px";

    candidateSlots.slice(0, 3).forEach((s) => {
      const item = document.createElement("div");
      item.style.background = "white";
      item.style.borderRadius = "10px";
      item.style.padding = "10px 14px";
      item.style.fontSize = "0.85rem";
      item.innerHTML =
        "<strong>" + s.start_time + "</strong><br>" + s.dentist_name + " · " + s.specialty;
      list.appendChild(item);
    });
    slotsPanel.appendChild(list);

    const link = document.createElement("a");
    link.className = "btn btn-primary";
    link.href =
      "/appointment?triage_level=" + encodeURIComponent(triageLevel) +
      "&reason=" + encodeURIComponent(reason || "");
    link.textContent = "Choose a slot & book";
    slotsPanel.appendChild(link);
  }

  async function sendMessage(text, inputType) {
    addBubble(text, "patient", inputType, null);

    try {
      const res = await fetch("/api/chat/message", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, input_type: inputType }),
      });
      const data = await res.json();

      if (!res.ok) {
        addBubble(data.error || "Something went wrong.", "agent", null, null);
        return;
      }

      addBubble(data.message, "agent", null, data.triage_level);

      if (data.route_taken === "appointment") {
        renderSlots(data.candidate_slots, data.triage_level, data.reason);
      } else {
        slotsPanel.style.display = "none";
      }
    } catch (err) {
      addBubble("Network error -- please try again.", "agent", null, null);
    }
  }

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = chatInput.value.trim();
    if (!text) return;
    chatInput.value = "";
    sendMessage(text, "text");
  });

  // --- Voice input via the browser's Web Speech API ---
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    micBtn.disabled = true;
    micStatus.textContent = "Voice input isn't supported in this browser -- please type instead.";
  } else {
    const recognizer = new SpeechRecognition();
    recognizer.lang = "en-US";
    recognizer.interimResults = false;
    recognizer.maxAlternatives = 1;

    let recording = false;

    micBtn.addEventListener("click", () => {
      if (recording) {
        recognizer.stop();
        return;
      }
      recognizer.start();
    });

    recognizer.onstart = () => {
      recording = true;
      micBtn.classList.add("recording");
      micStatus.textContent = "Listening...";
    };

    recognizer.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      micStatus.textContent = "";
      sendMessage(transcript, "voice");
    };

    recognizer.onerror = (event) => {
      micStatus.textContent = "Voice recognition error: " + event.error;
    };

    recognizer.onend = () => {
      recording = false;
      micBtn.classList.remove("recording");
    };
  }
})();
