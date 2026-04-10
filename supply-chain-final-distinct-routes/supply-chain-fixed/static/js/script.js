// SupplyWatch — Main JS
// Connects to Flask API endpoints and renders the dashboard

let currentCity = 'Chennai';
let dashboardData = {};
let allAlerts = [];
let charts = {};
let routeData = null;
let routeMap = null;
let routeLayers = [];
let routeMarkers = [];
let activeRouteKey = null;

// ── SECTION NAVIGATION ──────────────────────────────────
function showSection(id, el) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
  document.getElementById('sec-' + id).classList.add('active');
  el.classList.add('active');
  const titles = { dashboard: 'Dashboard', alerts: 'Alert Monitor', analysis: 'Risk Analysis', ai: 'AI Intelligence', charts: 'Analytics' };
  document.getElementById('topbarTitle').textContent = titles[id] || id;
  if (id === 'charts') renderCharts();
  if (id === 'analysis') renderAnalysis();
  if (id === 'alerts') renderAlerts();
}

function toggleSidebar() {
  document.getElementById('sidebar').classList.toggle('open');
}

function toggleTheme() {
  const html = document.documentElement;
  html.setAttribute('data-theme', html.getAttribute('data-theme') === 'dark' ? '' : 'dark');
}

// ── CITY CHANGE ──────────────────────────────────────────
function onCityChange() {
  currentCity = document.getElementById('citySelect').value;
  const src = document.getElementById('routeSource');
  if (src && !src.value.trim()) src.value = currentCity;
  loadDashboard();
  loadRouteOptimizer();
}

// ── LOAD DASHBOARD (calls /api/dashboard) ────────────────
async function loadDashboard() {
  try {
    const res = await fetch(`/api/dashboard?city=${encodeURIComponent(currentCity)}`);
    const data = await res.json();
    if (!data.success) throw new Error(data.error);
    dashboardData = data;
    renderDashboard(data);
    loadAlertsData();
    loadCitiesSummary();
  } catch (e) {
    toast('Error loading data: ' + e.message);
  }
}

function renderDashboard(d) {
  const r = d.risk;
  const w = d.weather;
  const t = d.traffic;
  const n = d.news;
  const level = r.level;

  // Hero
  document.getElementById('riskCity').textContent = d.city;
  document.getElementById('riskBadge').textContent = level + ' Risk';
  document.getElementById('riskBadge').style.background = riskBg(level);
  document.getElementById('riskBadge').style.color = riskTxt(level);
  document.getElementById('riskScoreBig').textContent = r.score;
  document.getElementById('riskScoreBig').style.color = riskColor(level);
  document.getElementById('riskDesc').textContent = w.description || '';
  document.getElementById('actionText').textContent = r.action || r.alert?.action || '';

  // Weather card
  const wl = scoreLevel(w.risk_score);
  setSignalCard('w', w.condition, `${w.temp_c?.toFixed(1)}°C · Wind ${w.wind_kmh?.toFixed(0)} kmh · Humidity ${w.humidity}%`, w.risk_score, wl);

  // Traffic card
  const tl = scoreLevel(t.risk_score);
  setSignalCard('t', t.congestion_level + ' Congestion', `Avg delay: ${t.avg_delay_minutes} min · Port: ${t.port_status}`, t.risk_score, tl);

  // News card
  const nScore = n.total_risk_score;
  const nl = scoreLevel(nScore);
  const kws = (n.articles || []).flatMap(a => a.keywords_found || []).slice(0, 3);
  setSignalCard('n', `${n.article_count} articles analysed`, kws.length ? 'Keywords: ' + kws.join(', ') : 'No high-risk keywords', nScore, nl);

  // Table
  buildAlertTable(d);
  updateSidebarTime();
}

function setSignalCard(prefix, main, detail, score, level) {
  document.getElementById(prefix + 'Main').textContent = main;
  document.getElementById(prefix + 'Detail').textContent = detail;
  document.getElementById(prefix + 'Score').textContent = score;
  document.getElementById(prefix + 'Score').style.background = riskBg(level);
  document.getElementById(prefix + 'Score').style.color = riskTxt(level);
  document.getElementById(prefix + 'Bar').style.width = score + '%';
  document.getElementById(prefix + 'Bar').style.background = riskColor(level);
}

// ── ALERTS ───────────────────────────────────────────────
async function loadAlertsData() {
  try {
    const res = await fetch('/api/alerts');
    const data = await res.json();
    if (!data.success) return;
    allAlerts = data.alerts;
    document.getElementById('alertBadge').textContent = data.alerts.filter(a => a.risk_level === 'High').length;
    buildAlertTable({ risk: dashboardData.risk });
  } catch (e) {}
}

function buildAlertTable(d) {
  const items = allAlerts.slice(0, 8);
  document.getElementById('tableCount').textContent = items.length + ' events';
  document.getElementById('alertsTableBody').innerHTML = items.map(a => `
    <tr>
      <td style="color:var(--text)">${a.title}</td>
      <td><span class="risk-pill ${a.risk_level.toLowerCase()}">${a.risk_level}</span></td>
      <td>${a.city}</td>
      <td style="font-size:11px">${a.source}</td>
      <td style="font-size:11px;color:var(--text3)">${timeAgo(a.timestamp)}</td>
    </tr>`).join('');
}

function filterAlerts() {
  const risk = document.getElementById('filterRisk').value;
  const city = document.getElementById('filterCity').value;
  const src = document.getElementById('filterSource').value;
  let f = allAlerts;
  if (risk) f = f.filter(a => a.risk_level === risk);
  if (city) f = f.filter(a => a.city === city);
  if (src) f = f.filter(a => a.source && a.source.includes(src));
  document.getElementById('alertsCount').textContent = f.length + ' alerts';
  document.getElementById('alertsContainer').innerHTML = f.map(a => `
    <div class="alert-card">
      <div><span class="risk-pill ${a.risk_level.toLowerCase()}">${a.risk_level}</span></div>
      <div class="alert-body">
        <div class="alert-title">${a.title}</div>
        <div class="alert-desc">${a.description}</div>
        <div class="alert-meta">
          <span class="alert-meta-item">${a.city}</span>
          <span class="alert-meta-item">·</span>
          <span class="alert-meta-item">${a.source}</span>
          <span class="alert-meta-item">·</span>
          <span class="alert-meta-item">${timeAgo(a.timestamp)}</span>
        </div>
      </div>
    </div>`).join('') || '<div class="muted" style="padding:20px">No alerts match filters</div>';
}

function renderAlerts() {
  document.getElementById('alertsCount').textContent = allAlerts.length + ' alerts';
  filterAlerts();
}

function clearFilters() {
  ['filterRisk', 'filterCity', 'filterSource'].forEach(id => document.getElementById(id).value = '');
  filterAlerts();
}

// ── ALL CITIES SUMMARY ───────────────────────────────────
async function loadCitiesSummary() {
  try {
    const res = await fetch('/api/all-cities-summary');
    const data = await res.json();
    if (!data.success) return;
    const grid = document.getElementById('citiesGrid');
    grid.innerHTML = data.summary.map(c => `
      <div class="city-card ${c.city === currentCity ? 'selected' : ''}" onclick="selectCity('${c.city}')">
        <div class="city-name">${c.city}</div>
        <div class="city-score-row">
          <span class="risk-pill ${c.level.toLowerCase()}">${c.level}</span>
          <span class="city-score" style="color:${riskColor(c.level)}">${c.score}</span>
        </div>
      </div>`).join('');
  } catch (e) {}
}

function selectCity(city) {
  document.getElementById('citySelect').value = city;
  onCityChange();
}

// ── ANALYSIS ─────────────────────────────────────────────
function renderAnalysis() {
  const d = dashboardData;
  if (!d.risk) return;
  const r = d.risk;
  const w = d.weather;
  const t = d.traffic;
  const n = d.news;

  document.getElementById('bWScore').textContent = w.risk_score;
  document.getElementById('bWBar').style.width = w.risk_score + '%';
  document.getElementById('bTScore').textContent = t.risk_score;
  document.getElementById('bTBar').style.width = t.risk_score + '%';
  const nScore = n.total_risk_score;
  document.getElementById('bNScore').textContent = nScore;
  document.getElementById('bNBar').style.width = nScore + '%';

  const kws = (n.articles || []).flatMap(a => a.keywords_found || []);
  document.getElementById('keywordsContent').innerHTML = kws.length
    ? [...new Set(kws)].map(k => `<span class="keyword-chip ${k.match(/cyclone|flood|strike|port closure|shutdown|collapse|earthquake/)? 'high-risk' : 'med-risk'}">${k}</span>`).join('')
    : '<span class="muted">No disruption keywords detected</span>';

  document.getElementById('newsFeed').innerHTML = (n.articles || []).map(a => `
    <div class="news-item">
      <div class="news-headline">${a.headline}</div>
      <div class="news-meta">
        <span>${a.source}</span><span>·</span>
        <span>${timeAgo(a.published)}</span>
        <span class="risk-pill ${scoreLevel(a.risk_contribution).toLowerCase()}" style="margin-left:4px">Risk ${a.risk_contribution}</span>
      </div>
    </div>`).join('');

  document.getElementById('trafficDetailPanel').innerHTML = `
    <div class="mini-stat-grid">
      <div class="mini-stat"><div class="mini-stat-label">Congestion</div><div class="mini-stat-val">${t.congestion_level || '—'}</div></div>
      <div class="mini-stat"><div class="mini-stat-label">Avg Delay</div><div class="mini-stat-val">${t.avg_delay_minutes || 0}<span style="font-size:11px;color:var(--text3)">min</span></div></div>
      <div class="mini-stat"><div class="mini-stat-label">Port Status</div><div class="mini-stat-val" style="font-size:12px">${t.port_status || 'N/A'}</div></div>
    </div>
    <div style="font-size:11px;font-weight:600;color:var(--text3);text-transform:uppercase;letter-spacing:0.4px;margin-bottom:8px">Affected Routes</div>
    ${(t.affected_routes || []).map(r => `<div class="traffic-route"><span class="traffic-route-name">${r}</span><span class="risk-pill medium">Affected</span></div>`).join('')}
    ${(t.incidents || []).length ? `<div style="font-size:11px;font-weight:600;color:var(--text3);text-transform:uppercase;letter-spacing:0.4px;margin:12px 0 8px">Active Incidents</div>${(t.incidents || []).map(i => `<div class="traffic-route"><div><div class="traffic-route-name">${i.type}</div><div class="traffic-incident">${i.location}</div></div><span class="risk-pill ${i.severity.toLowerCase()}">${i.severity}</span></div>`).join('')}` : ''}`;
}

// ── AI INTELLIGENCE ──────────────────────────────────────
async function runAiAnalysis() {
  const btn = document.getElementById('aiAnalyzeBtn');
  btn.disabled = true; btn.textContent = 'Analyzing...';
  const el = document.getElementById('aiAnalysis');
  el.textContent = '';

  const d = dashboardData;
  if (!d.risk) { el.textContent = 'Please load dashboard data first.'; btn.disabled = false; btn.textContent = 'Analyze City'; return; }

  const w = d.weather; const t = d.traffic; const n = d.news; const r = d.risk;
  const prompt = `You are a supply chain risk analyst. Analyze real-time data for ${currentCity}, India:

Weather: ${w.condition}, ${w.temp_c}°C, Wind ${w.wind_kmh} kmh, Humidity ${w.humidity}%. ${w.description}
Traffic: ${t.congestion_level} congestion, avg delay ${t.avg_delay_minutes} min, port: ${t.port_status}.
News: ${(n.articles||[]).map(a=>a.headline).join('; ')}
Overall risk score: ${r.score}/100 (${r.level})
Data source: ${w.source || 'system'}

Provide a concise 3-paragraph analysis covering: (1) current situation, (2) key risk factors, (3) immediate recommended actions for logistics managers. Be specific and actionable.`;

  try {
    const res = await fetch('/api/ai-analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ city: currentCity, prompt })
    });
    const data = await res.json();
    el.textContent = data.analysis || data.error || 'No response.';
  } catch (e) {
    el.textContent = 'AI analysis unavailable. ' + (r.action || '');
  }
  btn.disabled = false; btn.textContent = 'Analyze City';
}

async function sendAiMsg() {
  const input = document.getElementById('aiInput');
  const msg = input.value.trim();
  if (!msg) return;
  input.value = '';
  const btn = document.getElementById('aiSendBtn');
  btn.disabled = true; btn.textContent = '...';
  const el = document.getElementById('aiAnalysis');
  el.textContent = 'Thinking...';

  const d = dashboardData;
  const context = d.risk ? `City: ${currentCity}. Risk: ${d.risk.score}/100 (${d.risk.level}). Weather: ${d.weather?.condition}. Traffic: ${d.traffic?.congestion_level}. News: ${(d.news?.articles||[]).map(a=>a.headline).join('; ')}.` : `City: ${currentCity}.`;

  try {
    const res = await fetch('/api/ai-analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ city: currentCity, prompt: `Supply chain context: ${context}\n\nQuestion: ${msg}\n\nAnswer concisely and practically for logistics operations.` })
    });
    const data = await res.json();
    el.textContent = data.analysis || data.error || 'No response.';
  } catch (e) {
    el.textContent = 'AI service unavailable.';
  }
  btn.disabled = false; btn.textContent = 'Ask →';
}

function quickPrompt(p) {
  document.getElementById('aiInput').value = p;
  sendAiMsg();
}

// ── CHARTS ───────────────────────────────────────────────
async function renderCharts() {
  const d = dashboardData;
  if (!d.risk) return;
  const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
  const gc = isDark ? 'rgba(255,255,255,0.07)' : 'rgba(0,0,0,0.06)';
  const tc = isDark ? '#888' : '#999';

  // Trend chart
  try {
    const res = await fetch(`/api/trend?city=${encodeURIComponent(currentCity)}`);
    const data = await res.json();
    if (data.success) {
      if (charts.trend) charts.trend.destroy();
      charts.trend = new Chart(document.getElementById('trendChart'), {
        type: 'line',
        data: {
          labels: data.trend.map(t => t.timestamp),
          datasets: [{ label: 'Risk Score', data: data.trend.map(t => t.score), borderColor: '#378ADD', backgroundColor: 'rgba(55,138,221,0.07)', fill: true, tension: 0.4, pointRadius: 2 }]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { grid: { color: gc }, ticks: { color: tc, font: { size: 10 }, maxTicksLimit: 12 } }, y: { min: 0, max: 100, grid: { color: gc }, ticks: { color: tc, font: { size: 10 } } } } }
      });
    }
  } catch (e) {}

  // Contribution chart
  const w = d.weather; const t = d.traffic; const n = d.news;
  const wC = Math.round((w.risk_score || 0) * 0.35);
  const tC = Math.round((t.risk_score || 0) * 0.35);
  const nC = Math.round((n.total_risk_score || 0) * 0.30);
  if (charts.contrib) charts.contrib.destroy();
  charts.contrib = new Chart(document.getElementById('contribChart'), {
    type: 'doughnut',
    data: { labels: ['Weather', 'Traffic', 'News'], datasets: [{ data: [wC, tC, nC], backgroundColor: ['#378ADD', '#EF9F27', '#E24B4A'], borderWidth: 0 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, cutout: '65%' }
  });

  // City comparison
  try {
    const res = await fetch('/api/all-cities-summary');
    const data = await res.json();
    if (data.success) {
      if (charts.city) charts.city.destroy();
      const colors = data.summary.map(c => riskColor(c.level));
      charts.city = new Chart(document.getElementById('cityChart'), {
        type: 'bar',
        data: { labels: data.summary.map(c => c.city), datasets: [{ label: 'Risk Score', data: data.summary.map(c => c.score), backgroundColor: colors, borderWidth: 0, borderRadius: 3 }] },
        options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { min: 0, max: 100, grid: { color: gc }, ticks: { color: tc, font: { size: 10 } } }, y: { grid: { display: false }, ticks: { color: tc, font: { size: 11 } } } } }
      });
    }
  } catch (e) {}
}

// ── REFRESH & EXPORT ─────────────────────────────────────
async function refreshData() {
  const btn = document.getElementById('refreshBtn');
  btn.disabled = true; btn.textContent = '↻ Loading...';
  await loadDashboard();
  btn.disabled = false; btn.textContent = '↺ Refresh';
  toast('Data refreshed');
}

function exportAlerts() {
  window.location.href = `/api/export-alerts?city=${encodeURIComponent(currentCity)}`;
}

// ── HELPERS ──────────────────────────────────────────────
function riskColor(level) { return level === 'High' ? '#E24B4A' : level === 'Medium' ? '#EF9F27' : '#1D9E75'; }
function riskTxt(level) { return level === 'High' ? '#791F1F' : level === 'Medium' ? '#633806' : '#0F6E56'; }
function riskBg(level) { return level === 'High' ? '#FCEBEB' : level === 'Medium' ? '#FAEEDA' : '#E1F5EE'; }
function scoreLevel(s) { return s >= 65 ? 'High' : s >= 40 ? 'Medium' : 'Low'; }

function timeAgo(iso) {
  if (!iso) return '—';
  const diff = Date.now() - new Date(iso).getTime();
  const m = Math.floor(diff / 60000);
  if (m < 60) return m + 'm ago';
  const h = Math.floor(m / 60);
  if (h < 24) return h + 'h ago';
  return Math.floor(h / 24) + 'd ago';
}

function updateSidebarTime() {
  document.getElementById('sidebarTime').textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function toast(msg) {
  const el = document.createElement('div');
  el.className = 'toast';
  el.textContent = msg;
  document.getElementById('toastContainer').appendChild(el);
  setTimeout(() => el.remove(), 3000);
}

// ── INIT ─────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadDashboard();
  initializeRoutePanel();
  setInterval(updateSidebarTime, 30000);
});


function ensureRouteMap() {
  const mapEl = document.getElementById('routeMap');
  if (!mapEl || typeof L === 'undefined') return null;
  if (!routeMap) {
    routeMap = L.map('routeMap', { zoomControl: true, attributionControl: true }).setView([20.5937, 78.9629], 5);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      attribution: '&copy; OpenStreetMap contributors'
    }).addTo(routeMap);
  }
  setTimeout(() => routeMap.invalidateSize(), 100);
  return routeMap;
}

function routeKey(route) {
  return `${route.strategy}|${route.distance_km}|${route.duration_min}|${route.avg_risk}`;
}

function riskClass(score) {
  return score >= 65 ? 'high' : score >= 40 ? 'medium' : 'low';
}

function routeLineStyle(index, highlighted) {
  const palette = ['#2563eb', '#16a34a', '#f59e0b', '#ef4444'];
  const dashPatterns = [null, '12 8', '3 10', '18 10'];
  return {
    color: palette[index % palette.length],
    weight: highlighted ? 7 : 5,
    opacity: highlighted ? 0.98 : 0.78,
    lineCap: 'round',
    lineJoin: 'round',
    dashArray: highlighted ? null : dashPatterns[index % dashPatterns.length]
  };
}

function clearRouteMapLayers() {
  routeLayers.forEach(layer => layer.remove());
  routeMarkers.forEach(marker => marker.remove());
  routeLayers = [];
  routeMarkers = [];
}

function initializeRoutePanel() {
  const sourceEl = document.getElementById('routeSource');
  if (!sourceEl) return;
  sourceEl.value = '';
  document.getElementById('routeResolvedMeta').textContent = 'Enter an origin to compare road routes to major logistics hubs.';
  document.getElementById('routeApproxNote').textContent = 'The map will show a selected hub route plus safer or faster alternatives when available.';
  document.getElementById('hubResults').innerHTML = '<div class="muted">Top matching hubs will appear here.</div>';
  document.getElementById('routeResults').innerHTML = '<div class="muted">Enter a start location and click Find Hub Routes.</div>';
}

function renderHubCards() {
  const grid = document.getElementById('hubResults');
  if (!grid || !routeData || !routeData.hubs) return;
  grid.innerHTML = routeData.hubs.map((hub, idx) => `
    <div class="city-card ${routeData.selected_hub && routeData.selected_hub.id === hub.hub_id ? 'selected' : ''}" onclick="selectHub('${hub.hub_id}')">
      <div class="city-name">${idx === 0 ? '★ ' : ''}${hub.hub_name}</div>
      <div class="city-score-row">
        <span class="risk-pill ${hub.risk_level.toLowerCase()}">${hub.risk_level}</span>
        <span class="city-score" style="color:${riskColor(hub.risk_level)}">${hub.avg_risk}</span>
      </div>
      <div class="muted" style="font-size:12px;margin-top:6px">${hub.hub_type} · ${hub.hub_city}</div>
      <div class="muted" style="font-size:12px;margin-top:4px">${hub.distance_km} km · ${hub.duration_min} min</div>
      <div class="route-risk-banner" style="margin-top:8px">${(hub.top_risk_zones || []).slice(0,2).map(z => `<span class="route-risk-point">${z}</span>`).join('') || '<span class="route-risk-point">Stable corridor</span>'}</div>
    </div>`).join('');
}

function renderRouteMap(focusKey) {
  if (!routeData) return;
  const map = ensureRouteMap();
  if (!map) return;
  clearRouteMapLayers();
  const routes = [routeData.recommended_route, ...(routeData.alternative_routes || [])].filter(Boolean);
  const allBounds = [];

  routes.forEach((route, idx) => {
    const highlighted = routeKey(route) === focusKey;
    const geometry = route.geometry || [];
    const halo = L.polyline(geometry, {
      color: '#ffffff',
      weight: highlighted ? 11 : 8,
      opacity: highlighted ? 0.92 : 0.7,
      lineCap: 'round',
      lineJoin: 'round'
    }).addTo(map);
    const polyline = L.polyline(geometry, routeLineStyle(idx, highlighted)).addTo(map);
    polyline.bindPopup(`<strong>${route.strategy}</strong><br>${route.distance_km} km · ${route.duration_min} min · Risk ${route.avg_risk}/100${route.via_label ? `<br>Via ${route.via_label}` : ''}`);
    polyline.on('click', () => focusRouteOnMap(routeKey(route)));
    routeLayers.push(halo, polyline);
    geometry.forEach(point => allBounds.push(point));
  });

  const source = routeData.source_resolved;
  const hub = routeData.selected_hub;
  if (source) {
    const srcMarker = L.marker([source.lat, source.lon]).addTo(map);
    srcMarker.bindPopup(`<strong>Origin</strong><br>${source.short_name || source.display_name}`);
    routeMarkers.push(srcMarker);
  }
  if (hub) {
    const hubMarker = L.marker([hub.lat, hub.lon]).addTo(map);
    hubMarker.bindPopup(`<strong>${hub.name}</strong><br>${hub.type} · ${hub.city}`);
    routeMarkers.push(hubMarker);
  }

  if (allBounds.length > 1) map.fitBounds(allBounds, { padding: [28, 28] });
  else if (routeData.map_center) map.setView([routeData.map_center.lat, routeData.map_center.lon], 6);
}

function renderRouteSegments(route) {
  const el = document.getElementById('routeSegmentSummary');
  if (!el) return;
  const segs = route.segment_details || [];
  if (!segs.length) {
    el.innerHTML = '<span class="muted">No segment risk data available.</span>';
    return;
  }
  el.innerHTML = segs.map(seg => `
    <div class="route-segment-chip ${riskClass(seg.risk_score)}">
      <div>
        <div class="route-segment-title">${seg.zone}</div>
        <div class="route-segment-meta">${seg.context} · ${seg.distance_km} km</div>
      </div>
      <span class="risk-pill ${riskClass(seg.risk_score)}">${seg.risk_level} ${seg.risk_score}</span>
    </div>`).join('');
}

function focusRouteOnMap(key) {
  if (!routeData) return;
  activeRouteKey = key;
  const routes = [routeData.recommended_route, ...(routeData.alternative_routes || [])];
  const route = routes.find(item => routeKey(item) === key) || routeData.recommended_route;
  document.querySelectorAll('.route-card').forEach(el => el.classList.toggle('active-map', el.dataset.routeKey === key));
  renderRouteMap(key);
  renderRouteSegments(route);
}

async function selectHub(hubId) {
  const sourceEl = document.getElementById('routeSource');
  if (!sourceEl) return;
  await loadRouteOptimizer(hubId, sourceEl.value);
}

async function loadRouteOptimizer(hubId = null, overrideSource = null) {
  const sourceEl = document.getElementById('routeSource');
  if (!sourceEl) return;
  const source = (overrideSource || sourceEl.value || '').trim();
  const results = document.getElementById('routeResults');
  const errorEl = document.getElementById('routeError');
  errorEl.style.display = 'none';

  if (!source) {
    initializeRoutePanel();
    toast('Enter a start location first');
    return;
  }

  results.innerHTML = '<div class="muted">Calculating hub routes...</div>';
  document.getElementById('routeResolvedMeta').textContent = 'Resolving origin and comparing logistics hubs...';
  document.getElementById('routeApproxNote').textContent = '';
  document.getElementById('hubResults').innerHTML = '<div class="muted">Loading hub comparisons...</div>';

  try {
    const url = new URL('/api/optimize-route', window.location.origin);
    url.searchParams.set('source', source);
    if (hubId) url.searchParams.set('hub_id', hubId);
    const res = await fetch(url.toString());
    const data = await res.json();
    if (!data.success) throw new Error(data.error || 'Unable to calculate routes');
    routeData = data;
    renderRouteOptimizer();
  } catch (e) {
    routeData = null;
    results.innerHTML = '';
    errorEl.style.display = 'block';
    errorEl.textContent = e.message || 'Unable to calculate routes.';
    document.getElementById('hubResults').innerHTML = '';
    document.getElementById('routeSegmentSummary').innerHTML = '<span class="muted">Route risk breakdown will appear here.</span>';
  }
}

function renderRouteOptimizer() {
  if (!routeData) return;
  const results = document.getElementById('routeResults');
  const recommended = routeData.recommended_route;
  const alternatives = routeData.alternative_routes || [];
  const routes = [recommended, ...alternatives].filter(Boolean);
  document.getElementById('routeBadge').textContent = routeData.selected_hub ? routeData.selected_hub.name : 'Recommended';
  document.getElementById('routeResolvedMeta').textContent = `Origin: ${routeData.source_resolved.short_name || routeData.source_resolved.display_name} · comparing ${routeData.hubs.length} hub routes`;
  document.getElementById('routeApproxNote').textContent = routeData.approximation_note || '';
  renderHubCards();

  const card = route => {
    const key = routeKey(route);
    return `
    <div class="route-card ${route.strategy === 'Recommended' ? 'recommended' : ''}" data-route-key="${key}">
      <div class="route-card-top">
        <div>
          <div class="route-strategy">${route.strategy}</div>
          <div class="route-path">${route.destination_label}${route.via_label ? ` · via ${route.via_label}` : ''}</div>
        </div>
        <span class="risk-pill ${scoreLevel(route.avg_risk).toLowerCase()}">${scoreLevel(route.avg_risk)} Risk</span>
      </div>
      <div class="route-card-actions">
        <button class="route-mini-btn" onclick="focusRouteOnMap('${key}')">Show on map</button>
        <span class="route-risk-point">${(route.segment_details || []).length} monitored segments</span>
      </div>
      <div class="route-metrics">
        <div class="mini-stat"><div class="mini-stat-label">Distance</div><div class="mini-stat-val">${route.distance_km}<span style="font-size:11px;color:var(--text3)"> km</span></div></div>
        <div class="mini-stat"><div class="mini-stat-label">Duration</div><div class="mini-stat-val">${route.duration_min}<span style="font-size:11px;color:var(--text3)"> min</span></div></div>
        <div class="mini-stat"><div class="mini-stat-label">Avg Risk</div><div class="mini-stat-val">${route.avg_risk}<span style="font-size:11px;color:var(--text3)"> /100</span></div></div>
        <div class="mini-stat"><div class="mini-stat-label">Decision Score</div><div class="mini-stat-val">${route.decision_score}</div></div>
      </div>
      <div class="route-risk-banner">${(route.top_risk_zones || []).map(seg => `<span class="route-risk-point">${seg}</span>`).join('') || '<span class="route-risk-point">No critical zone highlighted</span>'}</div>
      <div class="route-summary">${route.summary}</div>
    </div>`;
  };

  results.innerHTML = routes.map(card).join('');
  activeRouteKey = routeKey(recommended);
  focusRouteOnMap(activeRouteKey);
}

async function useCurrentLocationForRoute() {
  const source = document.getElementById('routeSource');
  if (!navigator.geolocation) { toast('Geolocation not supported'); return; }
  source.value = 'Detecting current location...';
  navigator.geolocation.getCurrentPosition(
    pos => {
      source.value = `${pos.coords.latitude.toFixed(5)}, ${pos.coords.longitude.toFixed(5)}`;
      loadRouteOptimizer();
    },
    () => { source.value = ''; toast('Could not read current location'); },
    { enableHighAccuracy: true, timeout: 10000 }
  );
}
