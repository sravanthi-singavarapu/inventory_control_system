(() => {
  "use strict";

  const state = {
    actor: "admin",
    products: [],
    movements: [],
    submitHandler: null,
  };

  const $ = (id) => document.getElementById(id);

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message, variant = "info") {
    const toast = $("toast");
    toast.textContent = message;
    toast.className = `toast show ${variant}`;
    window.clearTimeout(showToast._timer);
    showToast._timer = window.setTimeout(() => {
      toast.className = "toast";
    }, 4200);
  }

  async function apiRequest(url, options = {}) {
    const headers = {
      "Content-Type": "application/json",
      "X-Actor": state.actor,
      ...(options.headers || {}),
    };
    const response = await fetch(url, { ...options, headers });
    if (!response.ok) {
      let detail = `Request failed (${response.status})`;
      try {
        const body = await response.json();
        if (typeof body.detail === "string") {
          detail = body.detail;
        } else if (Array.isArray(body.detail) && body.detail.length > 0) {
          detail = body.detail.map((e) => e.msg || JSON.stringify(e)).join("; ");
        }
      } catch (_) {
        // fallback to status message
      }
      throw new Error(detail);
    }
    return response.json();
  }

  function statusBadge(product) {
    if (!product.is_active) return '<span class="badge badge-inactive">INACTIVE</span>';
    if (product.stock_status === "OUT OF STOCK") {
      return '<span class="badge badge-out">OUT OF STOCK</span>';
    }
    if (product.stock_status === "LOW STOCK") {
      return '<span class="badge badge-low">LOW STOCK</span>';
    }
    return '<span class="badge badge-ok">OK</span>';
  }

  function movementBadge(mv) {
    if (mv.movement_type === "IN") {
      return '<span class="badge badge-ok">IN</span>';
    }
    return '<span class="badge badge-out">OUT</span>';
  }

  function openModal({ title, submitLabel = "Save", fields, onSubmit }) {
    $("modalTitle").textContent = title;
    $("modalSubmitBtn").textContent = submitLabel;
    const errorBox = $("modalError");
    errorBox.textContent = "";
    errorBox.classList.remove("visible");

    const container = $("modalFields");
    container.innerHTML = "";
    for (const f of fields) {
      const wrap = document.createElement("div");
      wrap.className = "form-field";
      const label = document.createElement("label");
      label.setAttribute("for", `fld_${f.name}`);
      label.textContent = f.label;
      wrap.appendChild(label);

      let input;
      if (f.type === "select") {
        input = document.createElement("select");
        for (const opt of f.options) {
          const option = document.createElement("option");
          option.value = opt.value;
          option.textContent = opt.label;
          if (opt.value === f.value) option.selected = true;
          input.appendChild(option);
        }
      } else {
        input = document.createElement("input");
        input.type = f.type || "text";
        if (f.step) input.step = f.step;
        if (f.placeholder) input.placeholder = f.placeholder;
        input.value = f.value ?? "";
      }
      input.id = `fld_${f.name}`;
      input.name = f.name;
      wrap.appendChild(input);
      container.appendChild(wrap);
    }

    state.submitHandler = onSubmit;
    $("modalBackdrop").classList.add("open");
    const firstInput = container.querySelector("input, select");
    if (firstInput) firstInput.focus();
  }

  function closeModal() {
    $("modalBackdrop").classList.remove("open");
    state.submitHandler = null;
  }

  async function loadUsers() {
    const users = await apiRequest("/users");
    const select = $("actorSelect");
    const activeUsers = users.filter((u) => u.is_active);
    if (!activeUsers.some((u) => u.username === state.actor) && activeUsers.length > 0) {
      state.actor = activeUsers[0].username;
    }
    select.innerHTML = activeUsers
      .map(
        (u) =>
          `<option value="${escapeHtml(u.username)}" ${
            u.username === state.actor ? "selected" : ""
          }>${escapeHtml(u.username)} (${escapeHtml(u.role)})</option>`
      )
      .join("");
  }

  async function loadKpisAndCatalogue() {
    const query = $("searchInput").value.trim();
    const includeInactive = $("includeInactiveChk").checked;
    $("exportCsvLink").href = `/reports/stock-csv?include_inactive=${includeInactive}`;

    const params = new URLSearchParams();
    if (query) params.set("q", query);
    if (includeInactive) params.set("include_inactive", "true");

    const [activeList, filteredList, lowList] = await Promise.all([
      apiRequest("/products"),
      apiRequest(`/products${params.toString() ? `?${params.toString()}` : ""}`),
      apiRequest("/reports/low-stock"),
    ]);

    state.products = filteredList;
    const totalUnits = activeList.reduce((sum, p) => sum + Number(p.current_stock || 0), 0);
    const totalValue = activeList.reduce((sum, p) => sum + Number(p.stock_value || 0), 0);

    $("kpiProducts").textContent = String(activeList.length);
    $("kpiUnits").textContent = String(totalUnits);
    $("kpiValue").textContent = `$${totalValue.toLocaleString("en-US", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
    $("kpiLow").textContent = String(lowList.length);

    renderCatalogue(filteredList);
    renderLowStock(lowList);
  }

  function renderCatalogue(products) {
    const body = $("catalogueBody");
    if (!products.length) {
      body.innerHTML = '<tr><td colspan="9" class="empty-cell">No matching products found.</td></tr>';
      return;
    }
    body.innerHTML = products
      .map(
        (p) => `
      <tr>
        <td class="mono">${escapeHtml(p.sku)}</td>
        <td class="wrap-cell">${escapeHtml(p.name)}</td>
        <td>${escapeHtml(p.category)}</td>
        <td class="num">$${Number(p.unit_price).toFixed(2)}</td>
        <td class="num">${p.current_stock}</td>
        <td class="num">${p.reorder_level}</td>
        <td class="num">$${Number(p.stock_value).toFixed(2)}</td>
        <td>${statusBadge(p)}</td>
        <td>
          <div class="row-actions">
            <button class="btn btn-sm" data-action="receive" data-sku="${escapeHtml(p.sku)}">+IN</button>
            <button class="btn btn-sm" data-action="issue" data-sku="${escapeHtml(p.sku)}">-OUT</button>
            <button class="btn btn-sm" data-action="adjust" data-sku="${escapeHtml(p.sku)}">Adjust</button>
            <button class="btn btn-sm" data-action="edit" data-sku="${escapeHtml(p.sku)}">Edit</button>
            <button class="btn btn-sm ${p.is_active ? "btn-danger" : ""}" data-action="toggle" data-sku="${escapeHtml(p.sku)}">
              ${p.is_active ? "Deactivate" : "Reactivate"}
            </button>
          </div>
        </td>
      </tr>`
      )
      .join("");
  }

  function renderLowStock(items) {
    const body = $("lowStockBody");
    if (!items.length) {
      body.innerHTML = '<tr><td colspan="8" class="empty-cell">All active products are above reorder levels.</td></tr>';
      return;
    }
    body.innerHTML = items
      .map(
        (p) => `
      <tr>
        <td class="mono">${escapeHtml(p.sku)}</td>
        <td class="wrap-cell">${escapeHtml(p.name)}</td>
        <td>${escapeHtml(p.category)}</td>
        <td class="num">$${Number(p.unit_price).toFixed(2)}</td>
        <td class="num">${p.current_stock}</td>
        <td class="num">${p.reorder_level}</td>
        <td>${statusBadge(p)}</td>
        <td>
          <button class="btn btn-sm btn-primary" data-action="receive" data-sku="${escapeHtml(p.sku)}">Restock (+IN)</button>
        </td>
      </tr>`
      )
      .join("");
  }

  async function loadMovements() {
    const params = new URLSearchParams();
    const sku = $("movSkuFilter").value.trim();
    const mtype = $("movTypeFilter").value;
    const adjOnly = $("movAdjOnlyChk").checked;
    const limit = $("movLimitInput").value.trim() || "100";

    if (sku) params.set("sku", sku);
    if (mtype) params.set("movement_type", mtype);
    if (adjOnly) params.set("adjustments_only", "true");
    params.set("limit", limit);

    const rows = await apiRequest(`/movements?${params.toString()}`);
    state.movements = rows;
    const body = $("movementsBody");
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="9" class="empty-cell">No stock movements found.</td></tr>';
      return;
    }
    body.innerHTML = rows
      .map((m) => {
        const adjTag = m.is_adjustment
          ? `<span class="badge badge-adj">${
              m.related_movement_id ? `ADJ #${m.related_movement_id}` : "ADJ"
            }</span>`
          : "";
        return `
        <tr>
          <td class="num mono">${m.id}</td>
          <td class="mono">${escapeHtml(m.movement_at.slice(0, 19).replace("T", " "))}</td>
          <td class="mono">${escapeHtml(m.sku)}</td>
          <td class="wrap-cell">${escapeHtml(m.product_name)}</td>
          <td>${movementBadge(m)}</td>
          <td class="num">${m.quantity}</td>
          <td>${escapeHtml(m.performed_by)}</td>
          <td class="wrap-cell">${adjTag}${escapeHtml(m.reference)}</td>
          <td>
            <button class="btn btn-sm" data-action="adjust-ref" data-sku="${escapeHtml(m.sku)}" data-id="${m.id}">Correct / Adjust</button>
          </td>
        </tr>`;
      })
      .join("");
  }

  async function loadDailySummary() {
    const targetDate = $("dailyDateInput").value;
    const url = targetDate
      ? `/reports/daily-summary?date=${encodeURIComponent(targetDate)}`
      : "/reports/daily-summary";
    const summary = await apiRequest(url);
    $("dailySummaryTotals").innerHTML = `
      <span><strong>Date:</strong> ${escapeHtml(summary.summary_date)}</span>
      <span><strong>Transactions:</strong> ${summary.transaction_count}</span>
      <span><strong>Total Received (IN):</strong> +${summary.total_received}</span>
      <span><strong>Total Issued (OUT):</strong> -${summary.total_issued}</span>
      <span><strong>Net Change:</strong> ${summary.net_change >= 0 ? "+" : ""}${summary.net_change}</span>
    `;

    const itemsBody = $("dailyItemsBody");
    if (!summary.items.length) {
      itemsBody.innerHTML = '<tr><td colspan="6" class="empty-cell">No stock movements recorded on this date.</td></tr>';
    } else {
      itemsBody.innerHTML = summary.items
        .map(
          (i) => `
        <tr>
          <td class="mono">${escapeHtml(i.sku)}</td>
          <td class="wrap-cell">${escapeHtml(i.product_name)}</td>
          <td class="num">${i.total_in}</td>
          <td class="num">${i.total_out}</td>
          <td class="num">${i.net_change >= 0 ? "+" : ""}${i.net_change}</td>
          <td class="num">${i.transaction_count}</td>
        </tr>`
        )
        .join("");
    }

    const mvBody = $("dailyMovementsBody");
    if (!summary.movements.length) {
      mvBody.innerHTML = '<tr><td colspan="7" class="empty-cell">No transactions for this date.</td></tr>';
    } else {
      mvBody.innerHTML = summary.movements
        .map(
          (m) => `
        <tr>
          <td class="num mono">${m.id}</td>
          <td class="mono">${escapeHtml(m.movement_at.slice(0, 19).replace("T", " "))}</td>
          <td class="mono">${escapeHtml(m.sku)}</td>
          <td>${movementBadge(m)}</td>
          <td class="num">${m.quantity}</td>
          <td>${escapeHtml(m.performed_by)}</td>
          <td class="wrap-cell">${m.is_adjustment ? '<span class="badge badge-adj">ADJ</span>' : ""}${escapeHtml(m.reference)}</td>
        </tr>`
        )
        .join("");
    }
  }

  async function loadReorderSuggestions() {
    const days = $("reordDaysInput").value.trim() || "28";
    const weeks = $("reordWeeksInput").value.trim() || "2";
    const onlyRec = $("reordOnlyChk").checked;
    const params = new URLSearchParams({
      lookback_days: days,
      target_weeks_cover: weeks,
      only_recommended: String(onlyRec),
    });
    const rows = await apiRequest(`/reports/reorder-suggestions?${params.toString()}`);
    const body = $("reorderBody");
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="10" class="empty-cell">No reorder suggestions found.</td></tr>';
      return;
    }
    body.innerHTML = rows
      .map(
        (s) => `
      <tr>
        <td class="mono">${escapeHtml(s.sku)}</td>
        <td class="wrap-cell">${escapeHtml(s.product_name)}</td>
        <td>${escapeHtml(s.category)}</td>
        <td class="num">${s.current_stock}</td>
        <td class="num">${s.reorder_level}</td>
        <td class="num">${s.total_sold_in_window}</td>
        <td class="num">${Number(s.avg_weekly_sales).toFixed(2)}</td>
        <td class="num">${s.target_stock_level}</td>
        <td class="num"><strong>${s.suggested_order_qty}</strong></td>
        <td class="num">$${Number(s.estimated_order_cost || 0).toFixed(2)}</td>
      </tr>`
      )
      .join("");
  }

  async function refreshAll() {
    await Promise.all([
      loadKpisAndCatalogue(),
      loadMovements(),
      loadDailySummary(),
      loadReorderSuggestions(),
    ]);
  }

  function showAddProductModal() {
    openModal({
      title: "Add Product [Admin]",
      submitLabel: "Add Product",
      fields: [
        { name: "sku", label: "Unique SKU", placeholder: "e.g. ELEC-1011" },
        { name: "name", label: "Product Name" },
        { name: "category", label: "Category", placeholder: "e.g. Audio, Storage" },
        { name: "unit_price", label: "Unit Price", type: "number", step: "0.01" },
        { name: "reorder_level", label: "Reorder Level", type: "number", value: "5" },
        { name: "initial_stock", label: "Opening Stock", type: "number", value: "0" },
      ],
      onSubmit: async (vals) => {
        const created = await apiRequest("/products", {
          method: "POST",
          body: JSON.stringify({
            sku: vals.sku,
            name: vals.name,
            category: vals.category,
            unit_price: Number(vals.unit_price),
            reorder_level: Number(vals.reorder_level),
            initial_stock: Number(vals.initial_stock),
          }),
        });
        await refreshAll();
        showToast(`Added product '${created.sku}' (${created.name}).`);
      },
    });
  }

  function showEditProductModal(sku) {
    const product = state.products.find((p) => p.sku === sku);
    if (!product) return;
    openModal({
      title: `Edit Product - ${product.sku}`,
      submitLabel: "Save Changes",
      fields: [
        { name: "new_sku", label: "SKU", value: product.sku },
        { name: "name", label: "Product Name", value: product.name },
        { name: "category", label: "Category", value: product.category },
        {
          name: "unit_price",
          label: "Unit Price",
          type: "number",
          step: "0.01",
          value: Number(product.unit_price).toFixed(2),
        },
        {
          name: "reorder_level",
          label: "Reorder Level",
          type: "number",
          value: String(product.reorder_level),
        },
      ],
      onSubmit: async (vals) => {
        const updated = await apiRequest(`/products/${encodeURIComponent(product.sku)}`, {
          method: "PATCH",
          body: JSON.stringify({
            new_sku: vals.new_sku,
            name: vals.name,
            category: vals.category,
            unit_price: Number(vals.unit_price),
            reorder_level: Number(vals.reorder_level),
          }),
        });
        await refreshAll();
        showToast(`Updated '${updated.sku}'.`);
      },
    });
  }

  function showStockMovementModal(direction, presetSku = "") {
    const isReceive = direction === "IN";
    openModal({
      title: isReceive ? "Receive Stock (+IN)" : "Issue Stock (-OUT)",
      submitLabel: isReceive ? "Record Receipt" : "Record Issue",
      fields: [
        { name: "sku", label: "Product SKU", value: presetSku },
        { name: "quantity", label: "Quantity", type: "number" },
        {
          name: "reference",
          label: isReceive ? "Reference / PO Note" : "Reference / Sale Order",
          placeholder: isReceive ? "e.g. PO-2026-01" : "e.g. INV-3050",
        },
        {
          name: "movement_at",
          label: "Date/Time ISO (leave blank for now)",
          placeholder: "YYYY-MM-DDTHH:MM:SS",
        },
      ],
      onSubmit: async (vals) => {
        const endpoint = isReceive ? "/stock/receive" : "/stock/issue";
        const res = await apiRequest(endpoint, {
          method: "POST",
          body: JSON.stringify({
            sku: vals.sku,
            quantity: Number(vals.quantity),
            reference: vals.reference,
            movement_at: vals.movement_at.trim() || null,
          }),
        });
        await refreshAll();
        if (!isReceive && res.is_low_stock) {
          showToast(
            `Issued ${res.movement.quantity} of '${res.movement.sku}'. LOW-STOCK ALERT (${res.current_stock} left)!`,
            "warn"
          );
        } else {
          showToast(
            `Recorded ${res.movement.movement_type} ${res.movement.quantity} for '${res.movement.sku}' (Stock: ${res.current_stock}).`
          );
        }
      },
    });
  }

  function showAdjustModal(presetSku = "", relatedId = "") {
    openModal({
      title: "Traceable Stock Adjustment",
      submitLabel: "Record Adjustment",
      fields: [
        { name: "sku", label: "Product SKU", value: presetSku },
        {
          name: "mode",
          label: "Adjustment Mode",
          type: "select",
          value: "delta",
          options: [
            { value: "delta", label: "Delta (+/- quantity)" },
            { value: "counted", label: "Counted Physical Stock" },
          ],
        },
        { name: "value", label: "Quantity Delta or Counted Stock", type: "number" },
        {
          name: "reason",
          label: "Traceable Reason / Audit Note",
          placeholder: "e.g. Physical stocktake correction",
        },
        { name: "related_movement_id", label: "Related Movement ID (optional)", value: relatedId },
        { name: "movement_at", label: "Date/Time ISO (leave blank for now)" },
      ],
      onSubmit: async (vals) => {
        const isCounted = vals.mode === "counted";
        const relRaw = vals.related_movement_id.trim();
        const res = await apiRequest("/stock/adjust", {
          method: "POST",
          body: JSON.stringify({
            sku: vals.sku,
            quantity_delta: isCounted ? null : Number(vals.value),
            counted_quantity: isCounted ? Number(vals.value) : null,
            reason: vals.reason,
            related_movement_id: relRaw ? Number(relRaw) : null,
            movement_at: vals.movement_at.trim() || null,
          }),
        });
        await refreshAll();
        showToast(
          `Recorded adjustment #${res.movement.id} for '${res.movement.sku}' (Stock: ${res.current_stock}).`
        );
      },
    });
  }

  function showCreateUserModal() {
    openModal({
      title: "Create User [Admin]",
      submitLabel: "Create User",
      fields: [
        { name: "username", label: "Username (no spaces)" },
        { name: "full_name", label: "Full Name" },
        {
          name: "role",
          label: "Role",
          type: "select",
          value: "STAFF",
          options: [
            { value: "STAFF", label: "STAFF" },
            { value: "ADMIN", label: "ADMIN" },
          ],
        },
      ],
      onSubmit: async (vals) => {
        const user = await apiRequest("/users", {
          method: "POST",
          body: JSON.stringify(vals),
        });
        await loadUsers();
        showToast(`Created user '${user.username}' (${user.role}).`);
      },
    });
  }

  function activateTab(tabName) {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tabName);
    });
    document.querySelectorAll(".panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `tab-${tabName}`);
    });
  }

  function bindEvents() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => activateTab(btn.dataset.tab));
    });

    $("kpiLowCard").addEventListener("click", () => activateTab("lowStock"));
    $("actorSelect").addEventListener("change", (e) => {
      state.actor = e.target.value;
      showToast(`Active user switched to '${state.actor}'.`);
    });

    $("newUserBtn").addEventListener("click", showCreateUserModal);
    $("addProductBtn").addEventListener("click", showAddProductModal);
    $("searchBtn").addEventListener("click", () => loadKpisAndCatalogue().catch((e) => showToast(e.message, "error")));
    $("clearSearchBtn").addEventListener("click", () => {
      $("searchInput").value = "";
      loadKpisAndCatalogue().catch((e) => showToast(e.message, "error"));
    });
    $("includeInactiveChk").addEventListener("change", () =>
      loadKpisAndCatalogue().catch((e) => showToast(e.message, "error"))
    );
    $("searchInput").addEventListener("keydown", (e) => {
      if (e.key === "Enter") loadKpisAndCatalogue().catch((err) => showToast(err.message, "error"));
    });

    $("movFilterBtn").addEventListener("click", () => loadMovements().catch((e) => showToast(e.message, "error")));
    $("movAdjOnlyChk").addEventListener("change", () => loadMovements().catch((e) => showToast(e.message, "error")));
    $("refreshLowBtn").addEventListener("click", () => loadKpisAndCatalogue().catch((e) => showToast(e.message, "error")));
    $("loadDailyBtn").addEventListener("click", () => loadDailySummary().catch((e) => showToast(e.message, "error")));
    $("calcReorderBtn").addEventListener("click", () => loadReorderSuggestions().catch((e) => showToast(e.message, "error")));
    $("reordOnlyChk").addEventListener("change", () => loadReorderSuggestions().catch((e) => showToast(e.message, "error")));

    $("catalogueBody").addEventListener("click", async (e) => {
      const btn = e.target.closest("button[data-action]");
      if (!btn) return;
      const { action, sku } = btn.dataset;
      if (action === "receive") showStockMovementModal("IN", sku);
      else if (action === "issue") showStockMovementModal("OUT", sku);
      else if (action === "adjust") showAdjustModal(sku);
      else if (action === "edit") showEditProductModal(sku);
      else if (action === "toggle") {
        const product = state.products.find((p) => p.sku === sku);
        if (!product) return;
        const verb = product.is_active ? "deactivate" : "reactivate";
        try {
          await apiRequest(`/products/${encodeURIComponent(sku)}/${verb}`, { method: "POST" });
          await refreshAll();
          showToast(`${product.is_active ? "Deactivated" : "Reactivated"} '${sku}'.`);
        } catch (err) {
          showToast(err.message, "error");
        }
      }
    });

    $("lowStockBody").addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-action='receive']");
      if (btn) showStockMovementModal("IN", btn.dataset.sku);
    });

    $("movementsBody").addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-action='adjust-ref']");
      if (btn) showAdjustModal(btn.dataset.sku, btn.dataset.id);
    });

    $("modalCloseBtn").addEventListener("click", closeModal);
    $("modalCancelBtn").addEventListener("click", closeModal);
    $("modalBackdrop").addEventListener("click", (e) => {
      if (e.target === $("modalBackdrop")) closeModal();
    });

    $("modalForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!state.submitHandler) return;
      const vals = {};
      $("modalFields")
        .querySelectorAll("input, select")
        .forEach((el) => {
          vals[el.name] = el.value;
        });
      const errorBox = $("modalError");
      errorBox.textContent = "";
      errorBox.classList.remove("visible");
      try {
        await state.submitHandler(vals);
        closeModal();
      } catch (err) {
        errorBox.textContent = err.message;
        errorBox.classList.add("visible");
      }
    });
  }

  async function init() {
    const validTabs = new Set(["catalogue", "movements", "lowStock", "dailySummary", "reorder"]);
    const requestedTab = new URLSearchParams(window.location.search).get("tab");
    if (requestedTab && validTabs.has(requestedTab)) {
      activateTab(requestedTab);
    }

    const today = new Date();
    const yyyy = today.getFullYear();
    const mm = String(today.getMonth() + 1).padStart(2, "0");
    const dd = String(today.getDate()).padStart(2, "0");
    $("dailyDateInput").value = `${yyyy}-${mm}-${dd}`;

    bindEvents();
    try {
      await loadUsers();
      await refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
