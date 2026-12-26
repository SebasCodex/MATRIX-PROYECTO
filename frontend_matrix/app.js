const state = {
  page: 1,
  limit: 20,
  total: 0,
  query: "",
  selected: null,
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function extraerMetaPreview(texto) {
  const limpio = String(texto ?? "").replace(/\*\*/g, "");
  const getCampo = (label) => {
    const m = limpio.match(new RegExp(`${label}\\s*:\\s*([^\\n]+)`, "i"));
    return m ? m[1].trim() : "";
  };
  return {
    fecha: getCampo("Fecha"),
    serie: getCampo("Serie"),
    equipo: getCampo("Equipo \\(modelo\\)") || getCampo("Equipo"),
  };
}

async function cargarReportes() {
  const listEl = document.getElementById("reportesList");
  listEl.innerHTML = `<div class="empty">Cargando reportes reales de Supabase...</div>`;

  const params = new URLSearchParams({ page: state.page, limit: state.limit });
  if (state.query) params.set("q", state.query);

  const res = await fetch(`/api/reportes?${params.toString()}`);
  const data = await res.json();

  if (data.error) {
    listEl.innerHTML = `<div class="empty">Error: ${esc(data.error)}</div>`;
    return;
  }

  state.total = data.total;
  document.getElementById("totalInfo").textContent = `${data.total} reportes válidos (R-)`;
  const totalPages = Math.max(1, Math.ceil(data.total / state.limit));
  document.getElementById("pageInfo").textContent = `Página ${state.page} de ${totalPages}`;
  document.getElementById("prevPage").disabled = state.page <= 1;
  document.getElementById("nextPage").disabled = state.page >= totalPages;

  if (!data.items.length) {
    listEl.innerHTML = `<div class="empty">No se encontraron reportes con ese criterio.</div>`;
    return;
  }

  listEl.innerHTML = "";
  data.items.forEach((item, idx) => {
    const meta = extraerMetaPreview(item.contenido_original);

    const div = document.createElement("div");
    div.className = "report-item" + (state.selected?.id === item.id ? " selected" : "");
    div.innerHTML = `
      <div class="report-item-top">
        <span class="rid">${esc(item.id)}</span>
        ${meta.fecha ? `<span class="chip">${esc(meta.fecha)}</span>` : ""}
      </div>
    `;
    div.addEventListener("click", () => seleccionarReporte(item, div));
    listEl.appendChild(div);

    if (!state.selected && idx === 0) {
      seleccionarReporte(item, div);
    }
  });
}

function seleccionarReporte(item, element) {
  state.selected = item;
  document.querySelectorAll(".report-item").forEach((el) => el.classList.remove("selected"));
  element.classList.add("selected");

  const meta = extraerMetaPreview(item.contenido_original);
  const metaHeader = [
    meta.equipo ? `<span class="chip chip-teal">${esc(meta.equipo)}</span>` : "",
    meta.serie ? `<span class="chip">${esc(meta.serie)}</span>` : "",
    meta.fecha ? `<span class="chip">${esc(meta.fecha)}</span>` : "",
  ]
    .filter(Boolean)
    .join("");

  document.getElementById("reporteDetalle").innerHTML = `
    <div class="detail-meta">
      <div>
        <strong class="detail-id">${esc(item.id)}</strong>
      </div>
      <div class="chips">${metaHeader}</div>
    </div>
    <pre class="code-view">${esc(item.contenido_original)}</pre>
  `;
}

async function abrirCita(reporteId) {
  state.query = reporteId;
  state.page = 1;
  document.querySelectorAll(".nav-btn").forEach((btn) => btn.classList.remove("active"));
  document.querySelector('[data-section="reportes"]').classList.add("active");
  document.querySelectorAll(".section").forEach((section) => section.classList.remove("active"));
  document.getElementById("sec-reportes").classList.add("active");
  document.getElementById("sectionTitle").textContent = "A. Reportes técnicos";
  document.getElementById("sectionSubtitle").textContent =
    "Consulta real de reportes anonimizados (IDs que inician con R-).";
  document.getElementById("searchInput").value = reporteId;

  await cargarReportes();
  const coincidencia = document.querySelector(".report-item");
  if (coincidencia) coincidencia.click();
}

function formatearRespuestaConCitas(texto) {
  return esc(texto).replace(
    /\[?(R-[A-Z0-9_-]+)\]?/g,
    '<button type="button" class="citation" data-cita="$1">$&</button>'
  );
}

document.querySelectorAll(".nav-btn").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".nav-btn").forEach((item) => item.classList.remove("active"));
    document.querySelectorAll(".section").forEach((section) => section.classList.remove("active"));
    button.classList.add("active");
    const section = button.dataset.section;
    document.getElementById(`sec-${section}`).classList.add("active");
    if (section === "reportes") {
      document.getElementById("sectionTitle").textContent = "A. Reportes técnicos";
      document.getElementById("sectionSubtitle").textContent =
        "Consulta real de reportes anonimizados (IDs que inician con R-).";
    } else {
      document.getElementById("sectionTitle").textContent = "B. Asistente IA";
      document.getElementById("sectionSubtitle").textContent =
        "Consultas técnicas basadas únicamente en reportes y wiki anonimizados.";
    }
  });
});

document.getElementById("chatForm").addEventListener("submit", async (event) => {
  event.preventDefault();

  const input = document.getElementById("chatInput");
  const button = document.getElementById("chatButton");
  const status = document.getElementById("chatStatus");
  const history = document.getElementById("chatHistory");
  const pregunta = input.value.trim();
  if (!pregunta) return;

  history.insertAdjacentHTML(
    "beforeend",
    `<div class="chat-message user">${esc(pregunta)}</div>`
  );
  input.value = "";
  button.disabled = true;
  status.textContent = "Consultando Gemini...";

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pregunta }),
    });
    const data = await res.json();
    const texto = data.respuesta || data.error || "No se recibió una respuesta.";
    history.insertAdjacentHTML(
      "beforeend",
      `<div class="chat-message assistant">${formatearRespuestaConCitas(texto)}</div>`
    );
    history.querySelectorAll(".citation").forEach((citation) => {
      citation.addEventListener("click", () => abrirCita(citation.dataset.cita));
    });
  } catch (error) {
    history.insertAdjacentHTML(
      "beforeend",
      '<div class="chat-message assistant">No se pudo contactar al asistente.</div>'
    );
  } finally {
    button.disabled = false;
    status.textContent = "";
    history.scrollTop = history.scrollHeight;
  }
});

document.getElementById("btnBuscar").addEventListener("click", () => {
  state.query = document.getElementById("searchInput").value.trim();
  state.page = 1;
  cargarReportes();
});

document.getElementById("searchInput").addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    state.query = e.target.value.trim();
    state.page = 1;
    cargarReportes();
  }
});

document.getElementById("prevPage").addEventListener("click", () => {
  if (state.page > 1) {
    state.page--;
    cargarReportes();
  }
});

document.getElementById("nextPage").addEventListener("click", () => {
  state.page++;
  cargarReportes();
});

cargarReportes();