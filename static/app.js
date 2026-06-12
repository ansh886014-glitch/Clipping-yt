const form = document.querySelector("#processForm");
const urlInput = document.querySelector("#urlInput");
const rightsInput = document.querySelector("#rightsInput");
const jobList = document.querySelector("#jobList");
const selectedStatus = document.querySelector("#selectedStatus");
const refreshButton = document.querySelector("#refreshJobs");
const assistantLog = document.querySelector("#assistantLog");
const activityList = document.querySelector("#activityList");
const sourceTitle = document.querySelector("#sourceTitle");
const sourceUrl = document.querySelector("#sourceUrl");
const sourceStatus = document.querySelector("#sourceStatus");
const metricClips = document.querySelector("#metricClips");
const metricScore = document.querySelector("#metricScore");
const estimatedViews = document.querySelector("#estimatedViews");

let activeJobId = null;
let pollTimer = null;

const stageOrder = ["queued", "downloading", "transcribing", "analyzing", "rendering", "uploading", "completed"];
const visibleStages = ["downloading", "transcribing", "analyzing", "rendering", "completed", "uploading"];

function seedWaveform() {
  const waveBars = document.querySelector("#waveBars");
  if (!waveBars) return;
  const bars = Array.from({ length: 180 }, (_, index) => {
    const wave = Math.abs(Math.sin(index * 0.19)) * 48;
    const noise = ((index * 29) % 37) + 10;
    const height = Math.max(10, Math.min(72, wave + noise));
    const color = index > 98 && index < 118 ? "#ffbe3d" : index % 29 < 8 ? "#ff3d86" : index % 37 < 15 ? "#a833ff" : "#315bff";
    return `<i style="height:${height}px; --bar-color:${color}"></i>`;
  });
  waveBars.innerHTML = bars.join("");
}

function setStages(status) {
  const normalized = status === "failed" ? "" : status;
  const activeIndex = stageOrder.indexOf(normalized);

  document.querySelectorAll(".stage").forEach((stage) => {
    const name = stage.dataset.stage;
    const stageIndex = stageOrder.indexOf(name);
    const isDone = activeIndex > stageIndex || normalized === "completed";
    stage.classList.toggle("active", name === normalized);
    stage.classList.toggle("done", isDone);
    const label = stage.querySelector("em");
    if (label) {
      label.textContent = name === normalized ? "In Progress" : isDone ? "Completed" : name === "uploading" ? label.textContent : "Waiting";
    }
  });
}

function statusClass(status) {
  if (status === "completed") return "good";
  if (status === "failed") return "bad";
  if (status === "queued") return "quiet";
  return "working";
}

function addAssistantLine(text) {
  const p = document.createElement("p");
  p.textContent = `> ${text}`;
  assistantLog.appendChild(p);
  while (assistantLog.children.length > 8) {
    assistantLog.removeChild(assistantLog.firstElementChild);
  }
}

function setStatus(status, message = "") {
  selectedStatus.textContent = status || "Ready";
  selectedStatus.className = `status-tag ${statusClass(status)}`;
  sourceStatus.textContent = status === "completed" ? "Completed" : status === "failed" ? "Failed" : status ? "Processing" : "Ready";
  sourceStatus.className = `status-tag ${status === "completed" ? "good" : status === "failed" ? "bad" : ""}`;
  if (message) addAssistantLine(message);
}

async function fetchJobs() {
  const response = await fetch("/api/jobs");
  const data = await response.json();
  renderJobs(data.jobs || []);
}

async function fetchJob(jobId) {
  const response = await fetch(`/api/jobs/${jobId}`);
  if (!response.ok) return;
  const job = await response.json();
  renderSelectedJob(job);
  setStages(job.status);
  setStatus(job.status, job.message);

  if (["completed", "failed"].includes(job.status) && pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
    await fetchJobs();
  }
}

function renderJobs(jobs) {
  if (!jobs.length) {
    jobList.innerHTML = renderSampleMoments();
    return;
  }

  const completedClips = jobs.reduce((total, job) => total + (job.result?.clips?.length || 0), 0);
  if (completedClips > 0) metricClips.textContent = String(completedClips).padStart(2, "0");

  jobList.innerHTML = jobs.slice(0, 5).map((job, index) => {
    const clip = job.result?.clips?.[0];
    const moment = clip?.moment_data;
    const score = moment?.virality_score || (job.status === "completed" ? 88 : 72);
    const time = moment ? `${formatSeconds(moment.start_time)} - ${formatSeconds(moment.end_time)}` : new Date(job.created_at + "Z").toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const title = moment?.title || job.url;
    return `
      <button class="moment-card job-row ${job.id === activeJobId ? "selected" : ""}" data-job-id="${job.id}">
        <strong>${escapeHtml(score)}</strong>
        <span>Viral Score</span>
        <p>${escapeHtml(time)} · ${escapeHtml(title)}</p>
      </button>
    `;
  }).join("");

  document.querySelectorAll(".job-row").forEach((row) => {
    row.addEventListener("click", () => {
      activeJobId = Number(row.dataset.jobId);
      fetchJob(activeJobId);
      fetchJobs();
    });
  });
}

function renderSampleMoments() {
  const samples = [
    ["94", "00:32 - 01:02", "Wait... he did WHAT?!"],
    ["91", "02:45 - 03:20", "This changed everything"],
    ["89", "06:12 - 06:48", "I can't believe this..."],
    ["92", "10:15 - 10:58", "The secret is out!"],
    ["88", "14:30 - 15:10", "Mind = Blown"],
  ];
  return samples.map(([score, time, title]) => `
    <article class="moment-card">
      <strong>${score}</strong>
      <span>Viral Score</span>
      <p>${time} · ${title}</p>
    </article>
  `).join("");
}

function renderSelectedJob(job) {
  const clips = job.result?.clips || [];
  const video = job.result?.original_video;

  if (video) {
    sourceTitle.textContent = video.title || "Untitled source";
    sourceUrl.textContent = video.webpage_url || video.video_id || "YouTube source";
    metricClips.textContent = String(Math.max(clips.length, 1)).padStart(2, "0");
  }

  if (!clips.length) {
    updatePreview(null);
    updateActivity(job.status, job.message || "Processing source video");
    return;
  }

  const best = clips
    .map((clip) => clip.moment_data || {})
    .sort((a, b) => Number(b.virality_score || 0) - Number(a.virality_score || 0))[0];

  updatePreview(best);
  updateActivity("completed", `Generated ${clips.length} short${clips.length === 1 ? "" : "s"}`);
}

function updatePreview(moment) {
  if (!moment) {
    metricScore.textContent = "87";
    estimatedViews.textContent = "254K - 1.2M";
    return;
  }

  const score = Number(moment.virality_score || 87);
  metricScore.textContent = String(score);
  const low = Math.max(18, Math.round(score * 3.2));
  const high = Math.max(low + 120, Math.round(score * 13.8));
  estimatedViews.textContent = `${low}K - ${high}K`;
}

function updateActivity(status, message) {
  const iconClass = status === "completed" ? "ok" : status === "failed" ? "hot" : "cap";
  const icon = status === "completed" ? "✓" : status === "failed" ? "!" : "▣";
  const row = document.createElement("div");
  row.innerHTML = `<span class="${iconClass}">${icon}</span><p>${escapeHtml(message)}</p><time>now</time>`;
  activityList.prepend(row);
  while (activityList.children.length > 4) {
    activityList.removeChild(activityList.lastElementChild);
  }
}

function formatSeconds(value) {
  const total = Number(value || 0);
  const minutes = Math.floor(total / 60);
  const seconds = Math.floor(total % 60);
  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const payload = {
    url: urlInput.value.trim(),
    hasRights: rightsInput.checked,
  };

  setStatus("queued", "Creating project job...");
  updateActivity("queued", "New source submitted");

  const response = await fetch("/api/process", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();

  if (!response.ok) {
    setStatus("failed", data.error || "Request failed");
    updateActivity("failed", data.error || "Request failed");
    return;
  }

  activeJobId = data.job_id;
  await fetchJobs();
  await fetchJob(activeJobId);

  if (pollTimer) clearInterval(pollTimer);
  pollTimer = setInterval(() => fetchJob(activeJobId), 3000);
});

refreshButton.addEventListener("click", fetchJobs);
seedWaveform();
setStages("");
fetchJobs();
