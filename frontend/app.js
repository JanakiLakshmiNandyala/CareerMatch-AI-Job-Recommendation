const API = "http://127.0.0.1:8000";
let currentUser = JSON.parse(localStorage.getItem("careerUser") || "null");

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function showAlert(message, type="info") {
  document.getElementById("alertBox").innerHTML =
    `<div class="alert alert-${type} alert-dismissible fade show" role="alert">${escapeHtml(message)}
    <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button></div>`;
}
async function request(path, options={}) {
  const response = await fetch(API + path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Something went wrong");
  return data;
}
function setUser(user) {
  currentUser = user;
  localStorage.setItem("careerUser", JSON.stringify(user));
  document.getElementById("userStatus").textContent = `✓ Signed in as ${user.name} (${user.email})`;
  document.getElementById("navUser").textContent = user.name;
}
function showSelectedFile() {
  const file = document.getElementById("resume").files[0];
  document.getElementById("selectedFile").textContent = file ? file.name : "No file selected";
}
async function register() {
  try {
    const data = await request("/register", {method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({name:document.getElementById("name").value,
        email:document.getElementById("email").value, password:document.getElementById("password").value})});
    setUser(data.user); showAlert(data.message, "success");
  } catch(e) { showAlert(e.message, "danger"); }
}
async function login() {
  try {
    const data = await request("/login", {method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({email:document.getElementById("email").value,
        password:document.getElementById("password").value})});
    setUser(data.user); showAlert(data.message, "success"); loadProfile();
  } catch(e) { showAlert(e.message, "danger"); }
}
async function loadProfile() {
  if (!currentUser) return;
  try {
    const p = await request(`/profile/${currentUser.id}`);
    if (p.skills.length) showSkills(p.skills);
  } catch(e) { console.error(e); }
}
function showSkills(skills) {
  document.getElementById("skillArea").innerHTML =
    `<h5>✦ Skills detected (${skills.length})</h5>` +
    (skills.length ? skills.map(s=>`<span class="skill">${escapeHtml(s)}</span>`).join("") :
    "<p class='text-secondary small'>No recognized skills found. Check your PDF text and try again.</p>");
}
async function uploadResume() {
  if (!currentUser) return showAlert("Please register or sign in first.", "warning");
  const file = document.getElementById("resume").files[0];
  if (!file) return showAlert("Choose a PDF resume first.", "warning");
  const form = new FormData(); form.append("file", file);
  try {
    const data = await request(`/upload-resume/${currentUser.id}`, {method:"POST", body:form});
    showSkills(data.skills); showAlert(data.message, "success"); getRecommendations();
  } catch(e) { showAlert(e.message, "danger"); }
}
async function getRecommendations() {
  if (!currentUser) return showAlert("Please sign in first.", "warning");
  try {
    const list = await request(`/recommendations/${currentUser.id}`);
    const target = document.getElementById("recommendations");
    target.innerHTML = list.map(job => `
      <div class="col-md-6"><div class="card job-card"><div class="card-body">
        <div class="job-match-label">Skills match</div>
        <div class="d-flex justify-content-between align-items-center gap-2"><h3>${escapeHtml(job.title)}</h3>
        <span class="match">${job.match_percentage}%</span></div>
        <p>${escapeHtml(job.description)}</p>
        <div class="small fw-bold mt-3 mb-1">Your matching skills</div>
        ${job.matched_skills.length ? job.matched_skills.map(s=>`<span class="skill">${escapeHtml(s)}</span>`).join("") : "<span class='text-secondary small'>No matches yet</span>"}
        <div class="small fw-bold mt-3 mb-1">Skills to develop</div>
        ${job.missing_skills.length ? job.missing_skills.map(s=>`<span class="skill missing">${escapeHtml(s)}</span>`).join("") : "<span class='text-success small'>You match all listed skills!</span>"}
      </div></div></div>`).join("");
  } catch(e) { showAlert(e.message, "warning"); }
}
async function loadJobs() {
  try {
    const jobs = await request("/jobs");
    document.getElementById("jobs").innerHTML = jobs.map(j=>`
      <div class="col-md-6 col-lg-4"><div class="card job-card"><div class="card-body">
        <h3>${escapeHtml(j.title)}</h3><p>${escapeHtml(j.description)}</p>
        ${j.skills.map(s=>`<span class="skill">${escapeHtml(s)}</span>`).join("")}
      </div></div></div>`).join("");
  } catch(e) { showAlert(e.message, "danger"); }
}
if (currentUser) {
  document.getElementById("userStatus").textContent = `✓ Signed in as ${currentUser.name} (${currentUser.email})`;
  document.getElementById("navUser").textContent = currentUser.name;
  loadProfile();
}
loadJobs();
