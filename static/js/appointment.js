(function () {
  const form = document.getElementById("appointment-form");
  const status = document.getElementById("booking-status");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const selected = form.querySelector('input[name="slot_id"]:checked');
    if (!selected) {
      status.textContent = "Please choose a slot first.";
      return;
    }

    const payload = {
      slot_id: selected.value,
      patient_name: document.getElementById("patient-name").value.trim(),
      phone: document.getElementById("patient-phone").value.trim(),
      email: document.getElementById("patient-email").value.trim(),
      reason: document.getElementById("patient-reason").value.trim(),
      triage_level: document.getElementById("triage-level").value,
    };

    status.textContent = "Booking...";

    try {
      const res = await fetch("/api/appointment/book", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();

      if (!res.ok) {
        status.textContent = data.error || "Could not book that slot.";
        return;
      }

      window.location.href = data.redirect;
    } catch (err) {
      status.textContent = "Network error -- please try again.";
    }
  });
})();
