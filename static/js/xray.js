(function () {
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("xray-file");
  const dropzoneLabel = document.getElementById("dropzone-label");
  const preview = document.getElementById("xray-preview");
  const form = document.getElementById("xray-form");
  const messageInput = document.getElementById("xray-message");
  const resultBox = document.getElementById("xray-result");
  const slotsPanel = document.getElementById("slots-panel");

  fileInput.addEventListener("change", () => {
    const file = fileInput.files[0];
    if (!file) return;
    dropzoneLabel.style.display = "none";
    preview.style.display = "block";
    preview.src = URL.createObjectURL(file);
  });

  ["dragover", "dragenter"].forEach((evt) =>
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.style.background = "#eef8f6";
    })
  );
  ["dragleave", "drop"].forEach((evt) =>
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.style.background = "white";
    })
  );
  dropzone.addEventListener("drop", (e) => {
    const file = e.dataTransfer.files[0];
    if (file) {
      fileInput.files = e.dataTransfer.files;
      fileInput.dispatchEvent(new Event("change"));
    }
  });

  function renderResult(data) {
    resultBox.style.display = "block";
    const severity = data.image_analysis ? data.image_analysis.severity : "unknown";
    resultBox.innerHTML =
      '<h3>PALL-VLM read</h3>' +
      '<p>' + data.message + '</p>' +
      '<span class="triage-badge triage-' + data.triage_level + '">' + data.triage_level.replace("_", " ") + '</span>' +
      '<p style="margin-top:10px;color:var(--muted);font-size:0.85rem;">Image severity signal: ' + severity + '</p>';
  }

  function renderSlots(candidateSlots, triageLevel, reason) {
    if (!candidateSlots || candidateSlots.length === 0) {
      slotsPanel.style.display = "none";
      return;
    }
    slotsPanel.style.display = "block";
    slotsPanel.innerHTML = "<h4>Suggested nearest appointment slots</h4>";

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
      item.innerHTML = "<strong>" + s.start_time + "</strong><br>" + s.dentist_name + " · " + s.specialty;
      list.appendChild(item);
    });
    slotsPanel.appendChild(list);

    const link = document.createElement("a");
    link.className = "btn btn-primary";
    link.href = "/appointment?triage_level=" + encodeURIComponent(triageLevel) +
      "&reason=" + encodeURIComponent(reason || "");
    link.textContent = "Choose a slot & book";
    slotsPanel.appendChild(link);
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const file = fileInput.files[0];
    if (!file) {
      alert("Please choose an X-ray image first.");
      return;
    }

    const formData = new FormData();
    formData.append("xray_image", file);
    formData.append("message", messageInput.value.trim());

    resultBox.style.display = "block";
    resultBox.innerHTML = "<p>Analyzing X-ray...</p>";

    try {
      const res = await fetch("/api/xray/analyze", { method: "POST", body: formData });
      const data = await res.json();

      if (!res.ok) {
        resultBox.innerHTML = "<p>" + (data.error || "Something went wrong.") + "</p>";
        return;
      }

      renderResult(data);

      if (data.route_taken === "appointment") {
        renderSlots(data.candidate_slots, data.triage_level, data.reason);
      } else {
        slotsPanel.style.display = "none";
      }
    } catch (err) {
      resultBox.innerHTML = "<p>Network error -- please try again.</p>";
    }
  });
})();
