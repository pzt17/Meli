const app = document.getElementById("app");

const money = (n, c) =>
  new Intl.NumberFormat("es-AR", { style: "currency", currency: c, maximumFractionDigits: 0 }).format(n);
const num = (n) => new Intl.NumberFormat("es-AR").format(n);

async function api(path) {
  const res = await fetch(path);
  if (!res.ok) {
    let msg = `Error ${res.status}`;
    try {
      const body = await res.json();
      if (body.detail) msg = body.detail;
    } catch (_) {}
    throw new Error(msg);
  }
  return res.json();
}

function route() {
  const hash = location.hash || "#/";
  const m = hash.match(/^#\/item\/(.+)$/);
  if (m) return showItem(decodeURIComponent(m[1]));
  return showHome();
}

async function showHome() {
  app.innerHTML = `<h1>Productos</h1><p class="muted">Elegí un producto para ver el detalle.</p><p class="muted">Cargando…</p>`;
  try {
    const items = await api("/api/items");
    app.innerHTML = `
      <h1>Productos</h1>
      <p class="muted">Elegí un producto para ver el detalle.</p>
      <ul class="grid">
        ${items
          .map(
            (it) => `
          <li>
            <a class="card" href="#/item/${encodeURIComponent(it.id)}">
              ${it.thumbnail ? `<img src="${it.thumbnail}" alt="">` : `<div class="ph">Sin imagen</div>`}
              <div class="body">
                <p class="price">${money(it.price, it.currency)}</p>
                <h2>${escapeHtml(it.title)}</h2>
              </div>
            </a>
          </li>`,
          )
          .join("")}
      </ul>`;
  } catch (err) {
    app.innerHTML = `<p class="err">${escapeHtml(err.message)}</p>`;
  }
}

async function showItem(id) {
  app.innerHTML = `<p class="muted">Cargando producto…</p>`;
  try {
    const item = await api(`/api/items/${encodeURIComponent(id)}`);
    const best = item.payment_methods.reduce((a, b) =>
      b.installments > a.installments ? b : a,
    );
    const cuota = Math.round(item.price / best.installments);

    app.innerHTML = `
      <p class="muted"><a href="#/">Inicio</a> / ${escapeHtml(item.category)}</p>
      <div class="layout">
        <div class="col">
          <section class="panel">
            <div class="gallery">
              <ul class="thumbs">
                ${item.images
                  .map(
                    (src, i) => `
                  <li><button type="button" data-i="${i}" class="${i === 0 ? "on" : ""}">
                    <img src="${src}" alt="">
                  </button></li>`,
                  )
                  .join("")}
              </ul>
              <img class="main-img" src="${item.images[0] || ""}" alt="${escapeHtml(item.title)}">
            </div>
          </section>
          <section class="panel">
            <h2>Características del producto</h2>
            <dl class="attrs">
              ${item.attributes
                .map((a) => `<div><dt>${escapeHtml(a.name)}</dt><dd>${escapeHtml(a.value)}</dd></div>`)
                .join("")}
            </dl>
          </section>
          <section class="panel">
            <h2>Descripción</h2>
            <p>${escapeHtml(item.description)}</p>
            <p class="muted">${escapeHtml(item.reviews_summary)}</p>
          </section>
          <section class="panel">
            <h2>Información sobre el vendedor</h2>
            <p><strong>${escapeHtml(item.seller.nickname)}</strong>
              ${item.seller.is_official_store ? '<span class="badge">Tienda oficial</span>' : ""}
            </p>
            <p class="muted">${escapeHtml(item.seller.location)} · ${num(item.seller.transactions)} ventas</p>
          </section>
          <section class="panel">
            <h2>Medios de pago</h2>
            <p class="green">
              ${
                best.interest_free
                  ? `Hasta <strong>${best.installments} cuotas sin interés</strong> de <strong>${money(cuota, "ARS")}</strong>`
                  : `Hasta <strong>${best.installments} cuotas</strong> con ${escapeHtml(best.name)}`
              }
            </p>
            <ul class="pays">
              ${item.payment_methods
                .map(
                  (m) => `
                <li><span>${escapeHtml(m.name)}</span>
                <span class="muted">${m.installments} cuotas${m.interest_free ? " sin interés" : ""}</span></li>`,
                )
                .join("")}
            </ul>
          </section>
        </div>
        <aside class="panel buy">
          <p class="muted">${item.condition === "new" ? "Nuevo" : "Usado"} | +${num(item.sold_quantity)} vendidos</p>
          <h1>${escapeHtml(item.title)}</h1>
          <p class="muted">${item.rating.average.toFixed(1)} (${num(item.rating.count)})</p>
          <p class="price big">${money(item.price, item.currency)}</p>
          <p class="green">${item.shipping.free_shipping ? "<strong>Envío gratis</strong> · " : ""}${escapeHtml(item.shipping.estimated_delivery)}</p>
          <p>Stock disponible: <strong>${num(item.available_quantity)}</strong></p>
          <button type="button" class="btn primary">Comprar ahora</button>
          <button type="button" class="btn secondary">Agregar al carrito</button>
        </aside>
      </div>`;

    const main = app.querySelector(".main-img");
    app.querySelectorAll(".thumbs button").forEach((btn) => {
      btn.addEventListener("click", () => {
        main.src = item.images[Number(btn.dataset.i)];
        app.querySelectorAll(".thumbs button").forEach((b) => b.classList.remove("on"));
        btn.classList.add("on");
      });
    });
  } catch (err) {
    app.innerHTML = `<p class="err">${escapeHtml(err.message)}</p><p><a href="#/">Volver</a></p>`;
  }
}

function escapeHtml(s) {
  return String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

window.addEventListener("hashchange", route);
route();
