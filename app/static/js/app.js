const resumeInput = document.getElementById("resume");
if (resumeInput) {
  resumeInput.addEventListener("change", () => {
    const file = resumeInput.files && resumeInput.files[0];
    const label = document.getElementById("file-name");
    if (label) label.textContent = file ? `${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)` : "PDF, DOCX or TXT · max 5 MB";
  });
}
