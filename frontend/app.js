const API_BASE = window.location.origin || 'http://localhost:8000'; // V15 Production Port

const configPanel = document.getElementById('config-panel');
const resultsPanel = document.getElementById('results-panel');
const loadingOverlay = document.getElementById('loading-overlay');
const loadingText = document.getElementById('loading-text');
const errorPanel = document.getElementById('error-panel');
const errorMessage = document.getElementById('error-message');
const statusText = document.getElementById('status-text');
const statusBar = document.getElementById('status-bar');
const tripForm = document.getElementById('trip-form');
const tripTitle = document.getElementById('trip-title');
const tripMeta = document.getElementById('trip-meta');
const dayTabs = document.getElementById('day-tabs');
const dayContent = document.getElementById('day-content');
const dayCounter = document.getElementById('day-counter');
const prevDayBtn = document.getElementById('prev-day');
const nextDayBtn = document.getElementById('next-day');
const backBtn = document.getElementById('back-btn');
const regenBtn = document.getElementById('regenerate-btn');
const errorDismiss = document.getElementById('error-dismiss');

let currentItinerary = null;
let currentDay = 0;
let formData = {};

const ICONS = {
  sightseeing: '[]',
  heritage: '[]',
  spiritual: '[]',
  nature: '[]',
  shopping: '[]',
  food: '[]',
  entertainment: '[]',
  default: '[]',
};

function esc(s) {
  if (!s) return '';
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}

function getIcon(cat) {
  return ICONS[(cat || '').toLowerCase()] || ICONS.default;
}

function getCatClass(cat) {
  const c = (cat || 'default').toLowerCase().replace(/\s+/g, '_');
  return `cat-${c}`;
}

function formatTime12(t) {
  if (!t || !t.includes(':')) return t || '';
  const [h, m] = t.split(':').map(Number);
  const ampm = h >= 12 ? 'PM' : 'AM';
  const h12 = h % 12 || 12;
  return `${h12}:${String(m).padStart(2, '0')} ${ampm}`;
}

function normalizeDayActivities(day) {
  if (!day) return [];
  if (Array.isArray(day.activities)) {
    return day.activities.map((a) => ({
      time: a.time || '',
      end_time: a.end_time || '',
      duration: a.duration || '',
      activity_name: a.name || a.activity_name || 'Activity',
      description: a.description || '',
      category: a.category || 'sightseeing',
      area_cluster: a.location || '',
    }));
  }

  if (Array.isArray(day.schedule)) {
    return day.schedule.map((a) => ({
      time: a.start_time || a.time || '',
      end_time: a.end_time || '',
      duration: a.duration || '',
      activity_name: a.activity_name || a.name || 'Activity',
      description: a.description || a.notes || '',
      category: a.category || 'sightseeing',
      area_cluster: a.area_cluster || '',
    }));
  }

  return [];
}

function getFormData() {
  const interests = document.getElementById('interests').value.trim();
  return {
    city: document.getElementById('city').value.trim(),
    days: parseInt(document.getElementById('days').value, 10) || 3,
    travelers_count: parseInt(document.getElementById('travelers').value, 10) || 2,
    traveler_type: document.getElementById('traveler-type').value,
    pace: document.getElementById('pace').value,
    interests: interests ? interests.split(',').map((s) => s.trim()).filter(Boolean) : [],
    travel_mode: 'walking',
    budget: '',
  };
}

function showLoading(msg) {
  loadingText.textContent = msg || 'Building your itinerary...';
  loadingOverlay.classList.remove('hidden');
}

function hideLoading() {
  loadingOverlay.classList.add('hidden');
}

function showError(msg) {
  errorMessage.textContent = msg;
  errorPanel.classList.remove('hidden');
  setTimeout(() => errorPanel.classList.add('hidden'), 9000);
}

errorDismiss.addEventListener('click', () => errorPanel.classList.add('hidden'));

async function checkHealth() {
  try {
    const r = await fetch(`${API_BASE}/health`);
    const d = await r.json();
    statusText.textContent = `Travel Planner Pro: Connected (v${d.version || '?'})`;
    statusBar.classList.remove('error');
  } catch {
    statusText.textContent = 'Backend: Disconnected';
    statusBar.classList.add('error');
  }
}

async function generate() {
  showLoading('Building your itinerary...');

  // Map frontend form data to V14 API format
  const payload = {
    destination: formData.city,
    days: formData.days,
    traveler_type: formData.traveler_type || 'solo',
    interests: formData.interests.length > 0 ? formData.interests : ['culture', 'heritage']
  };

  console.log('Sending V14 request:', payload);

  try {
    const r = await fetch(`${API_BASE}/generate-itinerary`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    const body = await r.json().catch(() => ({}));
    if (!r.ok) {
      const detail = body?.detail || body;
      const msg = detail?.message || detail?.error || (typeof detail === 'string' ? detail : 'Request failed');
      throw new Error(msg);
    }

    if (body.error) {
      throw new Error(body.message || body.error);
    }

    console.log('V14 Response:', body);

    currentItinerary = body;
    currentDay = 0;
    renderItinerary(body);
  } catch (err) {
    console.error('V14 Generation error:', err);
    showError(err?.message || 'Failed to generate itinerary');
  } finally {
    hideLoading();
  }
}

function renderItinerary(data) {
  configPanel.classList.add('hidden');
  resultsPanel.classList.remove('hidden');

  // Handle V14 response format
  const destination = data.destination || formData.city || 'Destination';
  tripTitle.textContent = `Trip to ${destination}`;

  // V14 specific metadata
  const tags = [
    destination,
    `${data.days || formData.days} days`,
    data.traveler_type || formData.traveler_type,
    `v${data.version || '14.0'}`,
  ];

  // Add V14 performance metrics
  if (data.processing_time) tags.push(`${(data.processing_time * 1000).toFixed(0)}ms`);
  if (data.cache_hit) tags.push('Cache Hit');
  if (data.llm_enhanced) tags.push('LLM Enhanced');

  tripMeta.innerHTML = tags
    .filter(Boolean)
    .map((t) => `<span class="meta-tag">${esc(String(t))}</span>`)
    .join('');

  // V14 uses days_data instead of days
  const days = data.days_data || data.days || [];
  dayTabs.innerHTML = days
    .map((d, i) => {
      const dayLabel = d.day || i + 1;
      const theme = d.theme || d.title || 'Exploration';
      return `<button class="day-tab ${i === currentDay ? 'active' : ''}" data-idx="${i}">Day ${dayLabel} - ${esc(theme)}</button>`;
    })
    .join('');

  dayTabs.querySelectorAll('.day-tab').forEach((tab) => {
    tab.addEventListener('click', () => {
      currentDay = parseInt(tab.dataset.idx, 10);
      renderDay(days[currentDay]);
      updateTabs();
    });
  });

  renderDay(days[currentDay]);
  updateTabs();
}

function renderDay(day) {
  if (!day) {
    dayContent.innerHTML = '<p>No data</p>';
    return;
  }

  const days = currentItinerary.days_data || currentItinerary.days || [];

  // Handle V14 format with activities array
  const activities = day.activities || [];

  let html = `
    <h2 class="day-title">${esc(day.title || `Day ${day.day || currentDay + 1}`)}</h2>
    <p class="day-subtitle">${esc(day.theme || day.subtitle || '')}</p>
  `;

  for (const activity of activities) {
    html += renderActivityCard(activity);
  }

  dayContent.innerHTML = html;
  dayCounter.textContent = `${currentDay + 1} / ${days.length}`;
  prevDayBtn.disabled = currentDay === 0;
  nextDayBtn.disabled = currentDay >= days.length - 1;
}

function renderActivityCard(activity) {
  const cat = activity.category || 'default';
  const icon = getIcon(cat);
  const time12 = formatTime12(activity.time || '');
  const duration = activity.duration || '';
  const title = activity.name || 'Activity';
  const location = activity.location || '';

  return `
  <div class="activity-card">
    <div class="card-header">
      <div class="card-header-left">
        <span class="card-icon">${icon}</span>
        <span class="card-title">${esc(title)}</span>
      </div>
      ${location ? `<div class="card-location">${esc(location)}</div>` : ''}
    </div>
    <div class="card-meta">
      <span class="card-time">${esc(time12)}</span>
      ${duration ? '<span class="card-sep">-</span>' : ''}
      ${duration ? `<span class="card-duration">${esc(duration)}</span>` : ''}
      <span class="card-category ${getCatClass(cat)}">${esc(String(cat).toUpperCase())}</span>
      ${activity.is_meal ? '<span class="card-meal">MEAL</span>' : ''}
      ${activity.is_experience ? '<span class="card-experience">EXPERIENCE</span>' : ''}
    </div>
    ${activity.description ? `<p class="card-description">${esc(activity.description)}</p>` : ''}
  </div>`;
}

function updateTabs() {
  dayTabs.querySelectorAll('.day-tab').forEach((tab, i) => {
    tab.classList.toggle('active', i === currentDay);
  });

  const active = dayTabs.querySelector('.day-tab.active');
  if (active) {
    active.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
  }
}

tripForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  formData = getFormData();
  if (!formData.city) {
    showError('Enter a destination city');
    return;
  }
  await generate();
});

prevDayBtn.addEventListener('click', () => {
  if (currentDay > 0) {
    currentDay -= 1;
    renderDay(currentItinerary.days[currentDay]);
    updateTabs();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
});

nextDayBtn.addEventListener('click', () => {
  const days = currentItinerary?.days || [];
  if (currentDay < days.length - 1) {
    currentDay += 1;
    renderDay(days[currentDay]);
    updateTabs();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
});

backBtn.addEventListener('click', () => {
  resultsPanel.classList.add('hidden');
  configPanel.classList.remove('hidden');
  errorPanel.classList.add('hidden');
  currentItinerary = null;
  currentDay = 0;
});

regenBtn.addEventListener('click', () => generate());

checkHealth();
