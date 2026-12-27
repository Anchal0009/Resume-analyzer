const resumeInput = document.getElementById("resume");
if (resumeInput) {
  resumeInput.addEventListener("change", () => {
    const file = resumeInput.files && resumeInput.files[0];
    const label = document.getElementById("file-name");
    if (label) label.textContent = file ? `${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)` : "PDF, DOCX or TXT · max 5 MB";
  });
}

const $ = (s) => document.querySelector(s);
const zone = $(".dropzone");
if (zone) {
  ["dragover", "drop"].forEach((n) => zone.addEventListener(n, (e) => e.preventDefault()));
  zone.addEventListener("drop", (e) => { resumeInput.files = e.dataTransfer.files; resumeInput.dispatchEvent(new Event("change")); });
  const jd = $('[name="job_description"]');
  jd.addEventListener("input", () => ($("#count").textContent = `${jd.value.length} characters`));
  jd.form.addEventListener("submit", () => { const b = jd.form.querySelector(".btn"); b.disabled = true; b.textContent = "Analyzing..."; });
}
document.querySelectorAll("[data-confirm]").forEach((f) => f.addEventListener("submit", (e) => confirm(f.dataset.confirm) || e.preventDefault()));
$("#search")?.addEventListener("input", (e) => document.querySelectorAll("tbody tr").forEach((r) => (r.hidden = !r.cells[0].textContent.toLowerCase().includes(e.target.value.toLowerCase()))));
try { if (localStorage.theme === "light") document.body.classList.add("light"); } catch {}
$("#theme").addEventListener("click", () => { const l = document.body.classList.toggle("light"); try { localStorage.theme = l ? "light" : "dark"; } catch {} });
