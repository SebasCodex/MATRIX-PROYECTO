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