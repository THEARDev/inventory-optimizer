// ===== Global State =====
let products = [];
let contextData = null;
let ordersData = null;
let currentBuffer = "balanced";
let salesChart = null;
let revenueChart = null;
let currentTab = "inventory";
let billItems = [];
let catalogItems = [];
let addedNames = new Set();

const todayStr = () => new Date().toISOString().split("T")[0];

// ===== Logout =====
const logoutBtn = document.getElementById("logoutBtn");
if (logoutBtn) {
    logoutBtn.onclick = async () => {
        await fetch("/api/logout", { method: "POST" });
        window.location.href = "/login";
    };
}

// ===== Tabs =====
document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.onclick = () => {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
        btn.classList.add("active");
        currentTab = btn.dataset.tab;
        document.getElementById(`tab-${currentTab}`).classList.add("active");
        if (currentTab === "sales") renderDailySales();
        if (currentTab === "orders") loadOrders();
        if (currentTab === "pos") {
            renderPosItemSelect();
            renderQuickProducts();
            renderBillItems();
            loadBills();
            loadSalesPredict();
        }
        if (currentTab === "analytics") {
            loadSalesPredict();
            loadAnalytics();
        }
    };
});

// ===== Catalog =====
async function loadCatalog() {
    const res = await fetch("/api/catalog");
    if (res.status === 401) return;
    const data = await res.json();
    catalogItems = data.items || [];
    addedNames = new Set(products.map(p => p.name.toLowerCase()));
    renderCatalog();
}

function renderCatalog() {
    const list = document.getElementById("catalogList");
    if (!list) return;
    const search = (document.getElementById("catalogSearch")?.value || "").toLowerCase().trim();
    const filtered = catalogItems.filter(it =>
        it.name.toLowerCase().includes(search)
    );

    list.innerHTML = "";
    if (filtered.length === 0) {
        list.innerHTML = '<div class="catalog-empty">No matching products in catalog.</div>';
        return;
    }

    filtered.forEach(item => {
        const already = addedNames.has(item.name.toLowerCase());
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "catalog-chip" + (already ? " added" : "");
        chip.innerHTML = `${already ? "✓" : "+"} ${item.name} <span class="chip-price">₹${item.price}</span>`;
        if (!already) {
            chip.onclick = async () => {
                await quickAddFromCatalog(item);
            };
        }
        list.appendChild(chip);
    });
}

async function quickAddFromCatalog(item) {
    const res = await fetch("/api/products", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            name: item.name,
            unit: item.unit,
            price: item.price,
            stock: 0,
            weather_sens: item.weather_sens
        })
    });
    if (res.ok) {
        addedNames.add(item.name.toLowerCase());
        await loadProducts();
        renderCatalog();
        renderInventory();
        renderDailySales();
        renderHistorySelect();
        renderPosItemSelect();
        renderQuickProducts();
    }
}

// ===== Add Product manually =====
const saveProductBtn = document.getElementById("saveProductBtn");
if (saveProductBtn) {
    saveProductBtn.onclick = async () => {
        const name = document.getElementById("newName").value.trim();
        if (!name) { alert("Product name required"); return; }
        const res = await fetch("/api/products", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                name,
                unit: document.getElementById("newUnit").value.trim() || "units",
                price: parseFloat(document.getElementById("newPrice").value) || 0,
                stock: parseFloat(document.getElementById("newStock").value) || 0,
                weather_sens: document.getElementById("newWeather").value
            })
        });
        if (res.ok) {
            document.getElementById("newName").value = "";
            document.getElementById("newUnit").value = "units";
            document.getElementById("newPrice").value = 0;
            document.getElementById("newStock").value = 0;
            document.getElementById("newWeather").value = "none";
            await loadProducts();
            addedNames = new Set(products.map(p => p.name.toLowerCase()));
            renderCatalog();
            renderInventory();
            renderDailySales();
            renderHistorySelect();
            renderPosItemSelect();
            renderQuickProducts();
        }
    };
}

// ===== Delete Product =====
async function deleteProduct(pid) {
    if (!confirm("Delete this product?")) return;
    await fetch(`/api/products/${pid}`, { method: "DELETE" });
    await loadProducts();
    addedNames = new Set(products.map(p => p.name.toLowerCase()));
    renderCatalog();
    renderInventory();
    renderDailySales();
    renderHistorySelect();
    renderPosItemSelect();
    renderQuickProducts();
}

// ===== Save Daily Sales =====
const saveDailySalesBtn = document.getElementById("saveDailySalesBtn");
if (saveDailySalesBtn) {
    saveDailySalesBtn.onclick = async () => {
        const dateVal = document.getElementById("saleDate").value || todayStr();
        const inputs = document.querySelectorAll(".sale-row input");
        let saved = 0;
        for (const inp of inputs) {
            const val = inp.value.trim();
            if (val === "") continue;
            const qty = parseFloat(val);
            if (isNaN(qty)) continue;
            await fetch(`/api/products/${inp.dataset.pid}/sale`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ qty, date: dateVal })
            });
            saved++;
        }
        if (saved === 0) { alert("No quantities entered"); return; }
        await loadProducts();
        await loadOrders();
        renderDailySales();
        renderHistorySelect();
        alert(`${saved} product(s) saved!`);
    };
}

// ===== Loaders =====
async function loadProducts() {
    const res = await fetch("/api/products");
    if (res.status === 401) { window.location.href = "/login"; return; }
    const data = await res.json();
    products = data.products;
}

async function loadContext() {
    const res = await fetch("/api/context");
    if (res.status === 401) { window.location.href = "/login"; return; }
    contextData = await res.json();
    renderTopContext();
}

async function loadOrders() {
    const res = await fetch("/api/orders", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ buffer: currentBuffer })
    });
    if (res.status === 401) { window.location.href = "/login"; return; }
    ordersData = await res.json();
    renderOrders();
}

async function loadBills() {
    const res = await fetch("/api/bills");
    if (res.status === 401) return;
    const data = await res.json();
    const container = document.getElementById("recentBills");
    if (!container) return;
    container.innerHTML = "";
    const billCount = document.getElementById("billCount");
    if (!data.bills || data.bills.length === 0) {
        container.innerHTML = '<div class="empty-mini">No bills yet. Create your first bill.</div>';
        if (billCount) billCount.textContent = "0 bills";
        return;
    }
    if (billCount) billCount.textContent = data.bills.length + " bills";
    data.bills.slice().reverse().slice(0, 10).forEach(b => {
        const el = document.createElement("div");
        el.className = "rb-item";
        el.innerHTML = `
            <div>
                <div class="rb-customer">${b.customer}</div>
                <div class="rb-date">${b.date} · ${b.time} · ${b.items.length} items${b.discount_percent ? " · " + b.discount_percent + "% off" : ""}</div>
            </div>
            <div class="rb-total">₹${b.total.toFixed(0)}</div>
            <div class="rb-actions">
                <button class="rb-btn print" title="Print / View">🖨️</button>
                <button class="rb-btn del" title="Delete">🗑️</button>
            </div>
        `;
        el.querySelector(".rb-btn.print").onclick = () => showBillModal(b);
        el.querySelector(".rb-btn.del").onclick = () => deleteBill(b);
        container.appendChild(el);
    });
}

async function deleteBill(bill) {
    if (!confirm(`Delete this bill?\nCustomer: ${bill.customer}\nAmount: ₹${bill.total}`)) return;
    const res = await fetch(`/api/bills/${bill.id}`, { method: "DELETE" });
    if (!res.ok) {
        const d = await res.json();
        alert(d.error || "Bill could not be deleted");
        return;
    }
    await loadProducts();
    await loadBills();
    await loadSalesPredict();
    await loadOrders();
    renderInventory();
    renderDailySales();
    renderHistorySelect();
    renderPosItemSelect();
    renderQuickProducts();
    if (currentTab === "analytics") loadAnalytics();
}

async function loadSalesPredict() {
    const res = await fetch("/api/sales-predict");
    if (res.status === 401) return;
    const data = await res.json();

    const revAvg = document.getElementById("revAvg");
    if (revAvg) {
        revAvg.textContent = "₹" + data.avg_revenue.toLocaleString("en-IN");
        document.getElementById("revPred").textContent = "₹" + data.predicted_today.toLocaleString("en-IN");
        document.getElementById("revTotal").textContent = "₹" + data.total_revenue.toLocaleString("en-IN");
        document.getElementById("revBills").textContent = data.total_bills;
    }

    const prList = document.getElementById("productRevenueList");
    if (prList) {
        prList.innerHTML = "";
        if (!data.product_revenue || data.product_revenue.length === 0) {
            prList.innerHTML = '<div class="empty-mini">No product sales yet.</div>';
        } else {
            data.product_revenue.forEach(pr => {
                const el = document.createElement("div");
                el.className = "pr-item";
                el.innerHTML = `
                    <span class="pr-name">${pr.name}</span>
                    <span class="pr-qty">${pr.qty.toFixed(0)} sold</span>
                    <span class="pr-rev">₹${pr.revenue.toFixed(0)}</span>
                `;
                prList.appendChild(el);
            });
        }
    }

    const revCanvas = document.getElementById("revenueChart");
    if (revCanvas) {
        const ctx = revCanvas.getContext("2d");
        if (revenueChart) revenueChart.destroy();
        const labels = ["D-6", "D-5", "D-4", "D-3", "D-2", "D-1", "Today"];
        revenueChart = new Chart(ctx, {
            type: "bar",
            data: {
                labels,
                datasets: [{
                    label: "Revenue",
                    data: data.last7_revenue,
                    backgroundColor: "#8FB8E8",
                    borderRadius: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { grid: { display: false }, ticks: { color: "#37455E", font: { size: 12 } } },
                    y: { beginAtZero: true, grid: { color: "#EDF1F8" }, ticks: { color: "#37455E", font: { size: 12 } } }
                }
            }
        });
    }

    const anaRev = document.getElementById("anaRevenue");
    if (anaRev) {
        anaRev.textContent = "₹" + data.total_revenue.toLocaleString("en-IN");
        document.getElementById("anaDiscount").textContent = "₹" + data.total_discount_given.toLocaleString("en-IN");
        document.getElementById("anaItemsSold").textContent = data.total_items_sold.toFixed(0);
    }
}

async function loadAnalytics() {
    const res = await fetch("/api/forecast-detail");
    if (res.status === 401) return;
    const data = await res.json();

    const totalEl = document.getElementById("anaTotalProducts");
    if (totalEl) totalEl.textContent = data.products.length;

    const list = document.getElementById("analyticsProducts");
    if (!list) return;
    list.innerHTML = "";
    if (!data.products || data.products.length === 0) {
        list.innerHTML = '<div class="empty-mini">No products yet.</div>';
        return;
    }

    const sorted = data.products.slice().sort((a, b) => (b.order_value || 0) - (a.order_value || 0));

    sorted.forEach((p, idx) => {
        const el = document.createElement("div");
        el.className = "ana-item";
        const trendLabel = p.trend === "up" ? "📈 Rising" : p.trend === "down" ? "📉 Falling" : "📊 Stable";
        const stockLabel = p.stock_status === "critical" ? "🚨 Stock Empty"
            : p.stock_status === "low" ? "⚠️ Low Stock"
            : p.stock_status === "high" ? "💤 Overstock"
            : "✅ OK";
        el.innerHTML = `
            <div class="ana-rank">#${idx + 1}</div>
            <div class="ana-info">
                <div class="ana-name">${p.name}</div>
                <div class="ana-sub">${p.need_data ? "Need 2+ days data" : `${trendLabel} · ${stockLabel} · ₹${p.price}/${p.unit}`}</div>
            </div>
            <div class="ana-qty">${p.need_data ? "—" : p.final_order + " " + p.unit}</div>
            <div class="ana-rev">${p.need_data ? "—" : "₹" + p.order_value.toLocaleString("en-IN")}</div>
        `;
        list.appendChild(el);
    });
}

// ===== Renderers =====
function renderTopContext() {
    if (!contextData) return;
    const cal = contextData.calendar;
    const w = contextData.weather;
    const calChip = document.getElementById("calChip");
    const weatherChip = document.getElementById("weatherChip");
    if (calChip) calChip.textContent = `📅 ${cal.day}, ${cal.date}${cal.holiday ? " · " + cal.holiday : ""}`;
    if (weatherChip) weatherChip.textContent = `${w.icon} ${w.label} · ${w.city}`;
}

function renderInventory() {
    const list = document.getElementById("inventoryList");
    if (!list) return;
    const countEl = document.getElementById("productCount");
    if (countEl) countEl.textContent = products.length + " products";
    list.innerHTML = "";
    if (products.length === 0) {
        list.innerHTML = '<div class="empty-mini">No products yet. Use the Quick Catalog or add manually.</div>';
        return;
    }
    const wtagLabels = {
        none: "No weather effect",
        rain: "🌧️ Sells more in rain",
        hot: "🔥 Sells more in heat",
        cold: "❄️ Sells more in cold"
    };
    products.forEach(p => {
        const item = document.createElement("div");
        item.className = "inv-item";
        item.innerHTML = `
            <div>
                <div class="inv-name">${p.name}</div>
                <div class="inv-stock">Stock: ${p.stock} ${p.unit} · ₹${p.price} · ${p.sales.length} entries</div>
            </div>
            <div class="inv-wtag">${wtagLabels[p.weather_sens] || ""}</div>
            <div class="inv-price">₹${p.price}</div>
            <button class="delete-btn" data-pid="${p.id}">Delete</button>
        `;
        item.querySelector(".delete-btn").onclick = () => deleteProduct(p.id);
        list.appendChild(item);
    });
}

function renderDailySales() {
    const list = document.getElementById("dailySalesList");
    if (!list) return;
    const dateInput = document.getElementById("saleDate");
    if (dateInput && !dateInput.value) dateInput.value = todayStr();
    const selectedDate = dateInput ? dateInput.value : todayStr();

    list.innerHTML = "";
    if (products.length === 0) {
        list.innerHTML = '<div class="empty-mini">Add products from "My Inventory" tab first.</div>';
        return;
    }
    products.forEach(p => {
        const existing = p.sales.find(s => s.date === selectedDate);
        const row = document.createElement("div");
        row.className = "sale-row";
        row.innerHTML = `
            <div>
                <div class="sale-name">${p.name}</div>
                <div class="sale-unit">${p.stock} ${p.unit} in stock</div>
            </div>
            <input type="number" data-pid="${p.id}" placeholder="0" value="${existing ? existing.qty : ""}">
            <div class="saved-mark">${existing ? "✓ Saved" : ""}</div>
        `;
        list.appendChild(row);
    });
}

function renderHistorySelect() {
    const sel = document.getElementById("historyProductSelect");
    if (!sel) return;
    sel.innerHTML = "";
    if (products.length === 0) return;
    products.forEach(p => {
        const opt = document.createElement("option");
        opt.value = p.id;
        opt.textContent = p.name;
        sel.appendChild(opt);
    });
    sel.onchange = () => renderSalesHistoryChart();
    renderSalesHistoryChart();
}

function renderSalesHistoryChart() {
    const sel = document.getElementById("historyProductSelect");
    const canvas = document.getElementById("salesHistoryChart");
    if (!sel || !canvas) return;
    const pid = sel.value;
    const p = products.find(x => x.id === pid);
    const ctx = canvas.getContext("2d");
    if (salesChart) salesChart.destroy();
    if (!p || p.sales.length === 0) {
        salesChart = new Chart(ctx, {
            type: "bar",
            data: { labels: [], datasets: [{ label: "No data", data: [] }] },
            options: { responsive: true, maintainAspectRatio: false }
        });
        return;
    }
    const sales = p.sales.slice().sort((a, b) => a.date.localeCompare(b.date)).slice(-7);
    const labels = sales.map(s => s.date.slice(5));
    const data = sales.map(s => s.qty);

    salesChart = new Chart(ctx, {
        type: "bar",
        data: {
            labels,
            datasets: [{
                label: "Sales",
                data,
                backgroundColor: "#8FB8E8",
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { display: false }, ticks: { color: "#37455E", font: { size: 12 } } },
                y: { beginAtZero: true, grid: { color: "#EDF1F8" }, ticks: { color: "#37455E", font: { size: 12 } } }
            }
        }
    });
}

function renderOrders() {
    const list = document.getElementById("ordersList");
    if (!list) return;
    list.innerHTML = "";
    if (!ordersData || products.length === 0) {
        list.innerHTML = '<div class="empty-mini">Add products and daily sales first to get order forecasts.</div>';
        return;
    }
    ordersData.products.forEach(p => {
        if (p.need_data) {
            list.innerHTML += `<div class="order-row">
                <div class="or-name">${p.name}</div>
                <div class="or-avg">—</div>
                <div class="or-final">—</div>
                <div class="or-reason">Need 2+ days of sales data</div>
            </div>`;
            return;
        }
        const badge = p.stock_status !== "ok"
            ? `<span class="or-badge ${p.stock_status}">${p.stock_status === "critical" ? "STOCK EMPTY!" : p.stock_status === "low" ? "LOW STOCK" : "OVERSTOCK"}</span>`
            : "";
        let reasons = [];
        if (p.cal_note) reasons.push(p.cal_note);
        if (p.weather_note) reasons.push(p.weather_note);

        list.innerHTML += `<div class="order-row">
            <div class="or-name">${p.name} ${badge}</div>
            <div class="or-avg">Avg: ${p.avg} ${p.unit}</div>
            <div class="or-final">${p.final_order} ${p.unit}</div>
            <div class="or-reason">${reasons.length ? reasons.join(" · ") : "Normal demand"}</div>
        </div>`;
    });
}

document.querySelectorAll(".bp").forEach(btn => {
    btn.onclick = () => {
        document.querySelectorAll(".bp").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        currentBuffer = btn.dataset.buffer;
        loadOrders();
    };
});

// ===== POS / Bill =====
function renderPosItemSelect() {
    const sel = document.getElementById("posItemSelect");
    if (!sel) return;
    sel.innerHTML = "";
    products.forEach(p => {
        const opt = document.createElement("option");
        opt.value = p.id;
        opt.textContent = `${p.name} — ₹${p.price}/${p.unit}`;
        sel.appendChild(opt);
    });
}

function renderQuickProducts() {
    const wrap = document.getElementById("quickProducts");
    if (!wrap) return;
    wrap.innerHTML = "";
    if (products.length === 0) return;
    products.slice(0, 6).forEach(p => {
        const chip = document.createElement("button");
        chip.type = "button";
        chip.className = "qp-chip";
        chip.textContent = `+ ${p.name}`;
        chip.onclick = () => {
            const existing = billItems.find(x => x.id === p.id);
            if (existing) existing.qty += 1;
            else billItems.push({ id: p.id, name: p.name, unit: p.unit, qty: 1, price: p.price });
            renderBillItems();
        };
        wrap.appendChild(chip);
    });
}

function renderBillItems() {
    const list = document.getElementById("billItemsList");
    if (!list) return;
    list.innerHTML = "";
    if (billItems.length === 0) {
        list.innerHTML = '<div class="empty-mini">No items. Select from dropdown or use quick chips.</div>';
    } else {
        billItems.forEach((it, i) => {
            const div = document.createElement("div");
            div.className = "bill-item";
            div.innerHTML = `
                <span class="bi-name">${it.name}</span>
                <span class="bi-qty">× ${it.qty} ${it.unit}</span>
                <span class="bi-total">₹${(it.qty * it.price).toFixed(0)}</span>
                <button class="bi-del" data-i="${i}">✕</button>
            `;
            div.querySelector(".bi-del").onclick = () => {
                billItems.splice(i, 1);
                renderBillItems();
            };
            list.appendChild(div);
        });
    }

    const subtotal = billItems.reduce((a, b) => a + b.qty * b.price, 0);
    const discountPct = parseFloat(document.getElementById("billDiscount")?.value || 0) || 0;
    const discountAmt = subtotal * discountPct / 100;
    const total = subtotal - discountAmt;

    const subEl = document.getElementById("billSubtotal");
    if (subEl) subEl.textContent = "₹" + subtotal.toFixed(0);
    const discLine = document.getElementById("discountLine");
    const discPctEl = document.getElementById("discountPct");
    const discAmtEl = document.getElementById("billDiscountAmt");
    if (discLine) {
        if (discountPct > 0) {
            discLine.style.display = "flex";
            discPctEl.textContent = discountPct + "%";
            discAmtEl.textContent = "-₹" + discountAmt.toFixed(0);
        } else {
            discLine.style.display = "none";
        }
    }
    const totalEl = document.getElementById("billTotal");
    if (totalEl) totalEl.textContent = "₹" + total.toFixed(0);

    const prev = document.getElementById("billPreview");
    if (prev) {
        if (billItems.length === 0) {
            prev.innerHTML = `<div class="bp-empty">
                <div class="bp-empty-ico">🧾</div>
                <p>Add items — receipt will appear here.</p>
            </div>`;
        } else {
            const custEl = document.getElementById("billCustomer");
            const cust = (custEl && custEl.value ? custEl.value : "Walk-in Customer").trim() || "Walk-in Customer";
            const shop = document.getElementById("storeName").textContent;
            const now = new Date();
            const dateTxt = now.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
            const timeTxt = now.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });
            let rows = "";
            billItems.forEach(it => {
                rows += `<div class="bp-item-row">
                    <span class="bp-item-name">${it.name}</span>
                    <span class="bp-item-qty">× ${it.qty}</span>
                    <span class="bp-item-total">₹${(it.qty * it.price).toFixed(0)}</span>
                </div>`;
            });
            let summaryHtml = `<div class="bp-summary"><div class="bp-summary-row"><span>Subtotal</span><span>₹${subtotal.toFixed(0)}</span></div>`;
            if (discountPct > 0) {
                summaryHtml += `<div class="bp-summary-row discount"><span>Discount (${discountPct}%)</span><span>-₹${discountAmt.toFixed(0)}</span></div>`;
            }
            summaryHtml += `</div>`;
            prev.innerHTML = `
                <div class="bp-header">
                    <h4>${shop}</h4>
                    <p>Bill Receipt</p>
                </div>
                <div class="bp-meta">
                    <span><strong>Customer:</strong> ${cust}</span>
                    <span><strong>${dateTxt}</strong> · ${timeTxt}</span>
                </div>
                <div class="bp-items">${rows}</div>
                ${summaryHtml}
                <div class="bp-total">
                    <span>Total</span>
                    <strong>₹${total.toFixed(0)}</strong>
                </div>
            `;
        }
    }
}

const posAddBtn = document.getElementById("posAddBtn");
if (posAddBtn) {
    posAddBtn.onclick = () => {
        const pid = document.getElementById("posItemSelect").value;
        const qty = parseFloat(document.getElementById("posQty").value) || 0;
        const prod = products.find(p => p.id === pid);
        if (!prod) return;
        if (qty <= 0) { alert("Enter quantity"); return; }
        const existing = billItems.find(x => x.id === pid);
        if (existing) existing.qty += qty;
        else billItems.push({ id: pid, name: prod.name, unit: prod.unit, qty, price: prod.price });
        document.getElementById("posQty").value = 1;
        renderBillItems();
    };
}

const posClearBtn = document.getElementById("posClearBtn");
if (posClearBtn) {
    posClearBtn.onclick = () => {
        billItems = [];
        document.getElementById("billCustomer").value = "";
        document.getElementById("billDiscount").value = 0;
        renderBillItems();
    };
}

const billDiscountEl = document.getElementById("billDiscount");
if (billDiscountEl) {
    billDiscountEl.addEventListener("input", () => renderBillItems());
}

const posSaveBtn = document.getElementById("posSaveBtn");
if (posSaveBtn) {
    posSaveBtn.onclick = async () => {
        if (billItems.length === 0) { alert("Add at least 1 item"); return; }
        const customer = document.getElementById("billCustomer").value.trim() || "Walk-in Customer";
        const discountPct = parseFloat(document.getElementById("billDiscount").value) || 0;
        const res = await fetch("/api/bills", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ customer, items: billItems, discount_percent: discountPct })
        });
        const data = await res.json();
        if (!res.ok) { alert(data.error || "Bill could not be saved"); return; }

        showBillModal(data.bill);
        billItems = [];
        document.getElementById("billCustomer").value = "";
        document.getElementById("billDiscount").value = 0;
        renderBillItems();
        await loadProducts();
        await loadOrders();
        await loadBills();
        await loadSalesPredict();
        renderInventory();
        renderDailySales();
    };
}

function showBillModal(bill) {
    document.getElementById("printShopName").textContent = document.getElementById("storeName").textContent;
    document.getElementById("printCustomer").textContent = bill.customer;
    document.getElementById("printDate").textContent = bill.date + " · " + bill.time;
    const tbody = document.getElementById("printBody");
    tbody.innerHTML = "";
    bill.items.forEach(it => {
        tbody.innerHTML += `<tr><td>${it.name}</td><td>${it.qty} ${it.unit}</td><td>₹${it.price}</td><td>₹${it.line_total}</td></tr>`;
    });
    document.getElementById("printSubtotal").textContent = "₹" + (bill.subtotal || bill.total).toFixed(0);
    const discRow = document.getElementById("printDiscountRow");
    if (bill.discount_percent && bill.discount_percent > 0) {
        discRow.style.display = "flex";
        document.getElementById("printDiscountPct").textContent = bill.discount_percent + "%";
        document.getElementById("printDiscountAmt").textContent = "-₹" + bill.discount_amount.toFixed(0);
    } else {
        discRow.style.display = "none";
    }
    document.getElementById("printTotal").textContent = "₹" + bill.total.toFixed(0);
    document.getElementById("printModal").classList.remove("hidden");
}

const printClose = document.getElementById("printClose");
if (printClose) {
    printClose.onclick = () => document.getElementById("printModal").classList.add("hidden");
}
const printBtn = document.getElementById("printBtn");
if (printBtn) {
    printBtn.onclick = () => window.print();
}

const billCustomerEl = document.getElementById("billCustomer");
if (billCustomerEl) billCustomerEl.addEventListener("input", () => renderBillItems());

// ===== Chatbot =====
const chatToggle = document.getElementById("chatToggle");
const chatPanel = document.getElementById("chatPanel");
const chatClose = document.getElementById("chatClose");
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const chatMessages = document.getElementById("chatMessages");

if (chatToggle) {
    chatToggle.onclick = () => chatPanel.classList.toggle("hidden");
    chatClose.onclick = () => chatPanel.classList.add("hidden");

    function addChatMsg(text, who) {
        const div = document.createElement("div");
        div.className = `chat-msg ${who}`;
        div.textContent = text;
        chatMessages.appendChild(div);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    async function sendChat(msg) {
        if (!msg.trim()) return;
        addChatMsg(msg, "user");
        chatInput.value = "";
        const thinking = document.createElement("div");
        thinking.className = "chat-msg bot";
        thinking.textContent = "Thinking...";
        chatMessages.appendChild(thinking);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: msg })
            });
            const data = await res.json();
            chatMessages.removeChild(thinking);
            addChatMsg(data.reply || "I didn't understand that.", "bot");
        } catch {
            chatMessages.removeChild(thinking);
            addChatMsg("Could not connect to server.", "bot");
        }
    }

    chatForm.onsubmit = (e) => {
        e.preventDefault();
        sendChat(chatInput.value);
    };

    document.querySelectorAll(".quick-chip").forEach(chip => {
        chip.onclick = () => sendChat(chip.dataset.q);
    });
}

// ===== Catalog search =====
const catalogSearch = document.getElementById("catalogSearch");
if (catalogSearch) {
    catalogSearch.addEventListener("input", () => renderCatalog());
}

// ===== Init =====
async function init() {
    const meRes = await fetch("/api/me");
    if (meRes.status === 401) { window.location.href = "/login"; return; }
    const me = await meRes.json();
    document.getElementById("storeName").textContent = me.store_name;
    document.getElementById("navUsername").textContent = me.username;

    await loadProducts();
    await loadContext();
    await loadOrders();
    await loadCatalog();

    renderInventory();
    renderDailySales();
    renderHistorySelect();
    renderOrders();
    renderPosItemSelect();
    renderQuickProducts();
    renderBillItems();
    loadBills();
    loadSalesPredict();
}

init();